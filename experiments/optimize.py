import numpy as np
import onnx
import torch
from onnxruntime.quantization import (
    CalibrationDataReader,
    QuantFormat,
    QuantType,
    quantize_static,
)

from app.core.verification import embed, encoder, paths


class Reader(CalibrationDataReader):
    def __init__(self, images):
        self.rows = iter({"face": x} for x in images)

    def get_next(self):
        return next(self.rows, None)


def optimize(calibration):
    torch.onnx.export(
        encoder("pytorch"),
        torch.from_numpy(calibration[0]),
        str(paths["fp32"]),
        opset_version=17,
        input_names=["face"],
        output_names=["embedding"],
    )
    onnx.checker.check_model(str(paths["fp32"]))
    encoder.cache_clear()
    delta = max(
        float(np.abs(embed("pytorch", x) - embed("fp32", x)).max()) for x in calibration
    )
    if not delta < 1e-4:
        raise RuntimeError(f"Parity failed {delta}")
    print("max FP32 deviation", delta, flush=True)
    quantize_static(
        str(paths["fp32"]),
        str(paths["int8"]),
        Reader(calibration),
        quant_format=QuantFormat.QDQ,
        activation_type=QuantType.QInt8,
        weight_type=QuantType.QInt8,
        per_channel=True,
        op_types_to_quantize=["Conv", "Gemm", "MatMul"],
    )
    onnx.checker.check_model(str(paths["int8"]))
    graph = onnx.load(str(paths["int8"])).graph
    dq = {n.output[0] for n in graph.node if n.op_type == "DequantizeLinear"}
    coverage = {}
    for op in ("Conv", "Gemm", "MatMul"):
        nodes = [n for n in graph.node if n.op_type == op]
        coverage[op] = {
            "total": len(nodes),
            "both_inputs_dequantized": sum(
                all(i in dq for i in n.input[:2]) for n in nodes
            ),
        }
    return {"max_abs_fp32_delta": delta, "qdq": coverage}
