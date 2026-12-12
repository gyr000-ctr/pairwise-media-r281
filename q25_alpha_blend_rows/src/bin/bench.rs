//! 打印带填充叠加的吞吐指标。
use std::time::Instant;

use q25_alpha_blend_rows::blend_rows;

fn lcg(state: &mut u64) -> u64 {
    *state = state
        .wrapping_mul(6364136223846793005)
        .wrapping_add(1442695040888963407);
    *state
}

fn main() {
    let width = 1920usize;
    let height = 1080usize;
    let stride = 1920usize;
    let mut st = 0x1234_5678u64;
    let span = stride * height;
    let mut a = vec![0u8; span];
    let mut b = vec![0u8; span];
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
    let mut out = vec![0u8; span];
    let _ = blend_rows(&a, &b, &p, width, height, stride, &mut out).expect("预热失败");

    let start = Instant::now();
    let got = blend_rows(&a, &b, &p, width, height, stride, &mut out).expect("合法输入被拒绝");
    let elapsed = start.elapsed().as_secs_f64();
    println!("pixels       : {}", got);
    println!("frame        : {}x{} stride {}", width, height, stride);
    println!("seconds      : {:.6}", elapsed);
    println!("pixels/sec   : {:.0}", got as f64 / elapsed.max(1e-9));
    println!("first[0..6]  : {:?}", &out[..6]);
}
