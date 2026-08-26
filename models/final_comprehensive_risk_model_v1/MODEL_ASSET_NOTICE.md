# 最终综合风险模型资产说明

本目录保存工作包 B 最终交付版使用的综合风险模型权重与清单。

## 文件内容

- `final_comprehensive_risk_model_general_arctic_routes.joblib`：通用北极航线综合风险模型。
- `final_comprehensive_risk_model_offshore_murmansk_to_offshore_dikson.joblib`：摩尔曼斯克外海至迪克森外海航线模型。
- `final_comprehensive_risk_model_tromso_to_svalbard.joblib`：特罗姆瑟至斯瓦尔巴航线模型。
- `manifest.json`：模型版本、文件大小、SHA256、输出字段和评估摘要。

## 使用边界

这些模型用于工作包 B 内部综合风险预测。正式交给工作包 C 的数据仍必须使用 `RiskFrame v2`，字段保持为：

- `risk_score`
- `risk_level`
- `hard_mask`
- `confidence`
- `environment_speed_factor`

不得把模型内部诊断字段直接加入 C 端正式 payload。

## 校验方式

```python
from arctic_route_risk.modeling import verify_final_model_assets

manifest = verify_final_model_assets()
print(manifest.model_version)
```

如模型文件缺失、大小不一致或 SHA256 不一致，校验函数会报错，防止损坏权重进入正式链路。

## 注意事项

当前模型已完成项目内训练和内部验证，但高风险样本数量仍有限。后续如果工作包 A 提供更多真实极端冰情、恶劣气象或通航拥挤样本，应继续进行回测和再训练。
