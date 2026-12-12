# -*- coding: utf-8 -*-
"""批统计对齐组件（桩）。

字节流由若干条批次记录首尾相接组成，每条记录：
  4 字节小端样本数 N（1..65535）
  N 个 float32 小端样本

同一段数据会被上游按任意字节数切块依次交出，块边界可落在批头、样本中间或跨到下一批。

调用方预分配 out_count / out_mean / out_absmax：
第 k 批的样本数写进 out_count[k]，均值写进 out_mean[k]，样本绝对值的最大值写进 out_absmax[k]，
返回批次数。均值要求与只读参照的相对偏差不超过万亿分之一；绝对值最大值要求逐位相同。

以下视为非法输入并拒绝，且拒绝之后组件仍可继续使用：样本数为 0、批头不完整、
样本字节数不足、样本含 NaN 或无穷、批次容量不足、尾部残字节。
"""


def align_batches(chunks, out_count, out_mean, out_absmax):
    """把批次记录对齐成逐批统计。

    chunks     -- 字节块序列，块边界可落在任意字节处
    out_count  -- 预分配的批次样本数数组
    out_mean   -- 预分配的批次均值数组（float64）
    out_absmax -- 预分配的批次绝对值最大值数组（float64）
    返回批次数；输入非法时拒绝。
    """
    raise NotImplementedError
