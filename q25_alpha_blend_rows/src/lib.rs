//! 带填充的逐像素加权叠加（待实现）。

/// 输入不被接受。
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct BlendError;

/// 把两路灰度平面按逐像素权重叠加后写进 `out`，返回写出的像素个数。
///
/// - `a`、`b` 为两路灰度平面，按 `stride` 字节一行存放，行宽 `width`，后接填充；
/// - `alpha` 为权重平面，按 `width * height` 字节紧凑存放，取值 0..=255；
/// - 第 y 行第 x 列的像素按权重 `alpha[y * width + x]` 混合：
///   `out[y * stride + x] = (a*p + b*(255-p) + 127) / 255`（整数除法，向下取整）；
/// - 行内填充字节保持 `out` 原有内容不动。
///
/// 返回写出的像素个数；`width` 或 `height` 为零时返回 0 且不写入任何字节。
/// 以下视为非法输入：`stride` 小于 `width`、权重平面长度不足、任一输入平面长度不足、
/// `out` 长度不足、`stride * height` 溢出。
pub fn blend_rows(
    a: &[u8],
    b: &[u8],
    alpha: &[u8],
    width: usize,
    height: usize,
    stride: usize,
    out: &mut [u8],
) -> Result<u64, BlendError> {
    let _ = (a, b, alpha, width, height, stride, out);
    todo!()
}
