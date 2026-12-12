//! 性质测试：逐像素一致、填充不动、非法拒绝、八线程一致、零堆分配、吞吐下限。
use std::alloc::{GlobalAlloc, Layout, System};
use std::cell::Cell;
use std::sync::Arc;
use std::time::Instant;

use q25_alpha_blend_rows::blend_rows;

fn lcg(state: &mut u64) -> u64 {
    *state = state
        .wrapping_mul(6364136223846793005)
        .wrapping_add(1442695040888963407);
    *state
}

fn build(seed: u64, width: usize, height: usize, stride: usize) -> (Vec<u8>, Vec<u8>, Vec<u8>) {
    let mut st = seed | 1;
    let n = stride * height;
    let mut a = vec![0u8; n];
    let mut b = vec![0u8; n];
    let mut p = vec![0u8; width * height];
    for v in a.iter_mut() {
        *v = (lcg(&mut st) >> 33) as u8;
    }
    for v in b.iter_mut() {
        *v = (lcg(&mut st) >> 33) as u8;
    }
    for v in p.iter_mut() {
        *v = (lcg(&mut st) >> 33) as u8;
    }
    (a, b, p)
}

fn naive(
    a: &[u8],
    b: &[u8],
    alpha: &[u8],
    width: usize,
    height: usize,
    stride: usize,
) -> Result<Vec<u8>, ()> {
    if width == 0 || height == 0 {
        return Ok(Vec::new());
    }
    if stride < width {
        return Err(());
    }
    let pixels = width.checked_mul(height).ok_or(())?;
    let span = stride.checked_mul(height).ok_or(())?;
    if alpha.len() < pixels || a.len() < span || b.len() < span {
        return Err(());
    }
    let mut out = vec![0xEEu8; span];
    for y in 0..height {
        for x in 0..width {
            let i = y * stride + x;
            let p = alpha[y * width + x] as u32;
            let v = a[i] as u32 * p + b[i] as u32 * (255 - p) + 127;
            out[i] = (v / 255) as u8;
        }
    }
    Ok(out)
}

#[test]
fn matches_naive_across_strides() {
    let cases = [
        (7u64, 1usize, 1usize, 1usize),
        (11, 33, 7, 48),
        (13, 64, 64, 64),
        (17, 257, 13, 300),
        (19, 511, 5, 512),
    ];
    for &(seed, w, h, stride) in cases.iter() {
        let (a, b, p) = build(seed, w, h, stride);
        let want = naive(&a, &b, &p, w, h, stride).unwrap();
        let span = stride * h;
        let mut out = vec![0xEEu8; span];
        let got = blend_rows(&a, &b, &p, w, h, stride, &mut out).unwrap();
        assert_eq!(got as usize, w * h, "像素个数不一致");
        assert_eq!(out, want, "seed={} w={} h={} stride={}", seed, w, h, stride);
    }
}

#[test]
fn weight_extremes_and_mixed_rows() {
    let (a, b, p) = build(23, 97, 6, 101);
    let want = naive(&a, &b, &p, 97, 6, 101).unwrap();
    let mut out = vec![0xEEu8; 101 * 6];
    blend_rows(&a, &b, &p, 97, 6, 101, &mut out).unwrap();
    assert_eq!(out, want);

    for value in [0u8, 255u8] {
        let alpha = vec![value; 97 * 6];
        let mut flat = vec![0xEEu8; 101 * 6];
        blend_rows(&a, &b, &alpha, 97, 6, 101, &mut flat).unwrap();
        let expect = naive(&a, &b, &alpha, 97, 6, 101).unwrap();
        assert_eq!(flat, expect, "权重全为 {} 时不一致", value);
        for y in 0..6 {
            for x in 0..97 {
                let i = y * 101 + x;
                if value == 0 {
                    assert_eq!(flat[i], b[i], "零权重应完全取第二路");
                } else {
                    assert_eq!(flat[i], a[i], "满权重应完全取第一路");
                }
            }
        }
    }
}

#[test]
fn degenerate_is_empty() {
    let mut out = [7u8; 4];
    assert_eq!(blend_rows(&[], &[], &[], 0, 5, 5, &mut out).unwrap(), 0);
    assert_eq!(blend_rows(&[], &[], &[], 5, 0, 5, &mut out).unwrap(), 0);
    assert_eq!(out, [7u8; 4], "零尺寸时不得写入");
}

#[test]
fn rejects_malformed_planes_and_recovers() {
    let (a, b, p) = build(29, 16, 4, 20);
    let want = naive(&a, &b, &p, 16, 4, 20).unwrap();
    let mut out = vec![0xEEu8; 20 * 4];

    assert!(
        blend_rows(&a, &b, &p, 16, 4, 15, &mut out).is_err(),
        "步长小于行宽未拒绝"
    );
    let mut short_alpha = p.clone();
    short_alpha.pop();
    assert!(
        blend_rows(&a, &b, &short_alpha, 16, 4, 20, &mut out).is_err(),
        "权重平面不足未拒绝"
    );
    let mut short_a = a.clone();
    short_a.pop();
    assert!(
        blend_rows(&short_a, &b, &p, 16, 4, 20, &mut out).is_err(),
        "输入平面不足未拒绝"
    );
    let mut short_out = vec![0u8; 20 * 4 - 1];
    assert!(
        blend_rows(&a, &b, &p, 16, 4, 20, &mut short_out).is_err(),
        "输出容量不足未拒绝"
    );
    assert!(
        blend_rows(&a, &b, &p, 1, usize::MAX / 2, 3, &mut out).is_err(),
        "尺寸溢出未拒绝"
    );

    assert_eq!(blend_rows(&a, &b, &p, 16, 4, 20, &mut out).unwrap(), 64);
    assert_eq!(out, want, "拒绝之后结果与参照不一致");
}

struct Counting;

thread_local! {
    static ARMED: Cell<bool> = const { Cell::new(false) };
    static COUNT: Cell<u64> = const { Cell::new(0) };
}

unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        if ARMED.try_with(|a| a.get()).unwrap_or(false) {
            let _ = COUNT.try_with(|c| c.set(c.get() + 1));
        }
        System.alloc(layout)
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        System.dealloc(ptr, layout)
    }

    unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, new_size: usize) -> *mut u8 {
        if ARMED.try_with(|a| a.get()).unwrap_or(false) {
            let _ = COUNT.try_with(|c| c.set(c.get() + 1));
        }
        System.realloc(ptr, layout, new_size)
    }
}

#[global_allocator]
static ALLOC: Counting = Counting;

#[test]
fn call_allocates_nothing_on_heap() {
    let (a, b, p) = build(31, 320, 200, 340);
    let mut out = vec![0u8; 340 * 200];
    COUNT.with(|c| c.set(0));
    ARMED.with(|a| a.set(true));
    let result = blend_rows(&a, &b, &p, 320, 200, 340, &mut out);
    ARMED.with(|a| a.set(false));
    assert!(result.is_ok(), "合法输入被拒绝");
    assert_eq!(COUNT.with(|c| c.get()), 0, "调用期间发生堆分配");
}

#[test]
fn eight_threads_agree_with_single() {
    let (a, b, p) = build(37, 333, 97, 340);
    let want = naive(&a, &b, &p, 333, 97, 340).unwrap();
    let a = Arc::new(a);
    let b = Arc::new(b);
    let p = Arc::new(p);
    let mut handles = Vec::new();
    for _ in 0..8 {
        let a = Arc::clone(&a);
        let b = Arc::clone(&b);
        let p = Arc::clone(&p);
        handles.push(std::thread::spawn(move || {
            let mut out = vec![0xEEu8; 340 * 97];
            let n = blend_rows(&a, &b, &p, 333, 97, 340, &mut out).unwrap();
            (n, out)
        }));
    }
    for h in handles {
        let (n, out) = h.join().expect("线程 panic");
        assert_eq!(n as usize, 333 * 97);
        assert_eq!(out, want, "八线程结果与单线程不一致");
    }
}

#[test]
fn throughput_meets_floor() {
    let (a, b, p) = build(0x5EED, 2048, 1024, 2048);
    let mut out = vec![0u8; 2048 * 1024];
    blend_rows(&a, &b, &p, 2048, 1024, 2048, &mut out).expect("预热失败");
    blend_rows(&a, &b, &p, 2048, 1024, 2048, &mut out).expect("预热失败");
    let start = Instant::now();
    let got = blend_rows(&a, &b, &p, 2048, 1024, 2048, &mut out).expect("合法输入被拒绝");
    let elapsed = start.elapsed().as_secs_f64();
    let rate = got as f64 / elapsed.max(1e-9);
    assert_eq!(got as usize, 2048 * 1024);
    assert!(rate >= 4.0e8, "吞吐仅 {:.3e} 像素/秒", rate);
}
