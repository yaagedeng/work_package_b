# 工作包 B 最终交付模型说明

## 1. 交付定位

工作包 B 位于工作包 A 与工作包 C 之间，职责是把工作包 A 统一处理后的北极航道环境数据转换为工作包 C 可以直接使用的逐小时风险场。当前交付版以导师提出的多时效风险预测思路为目标，保留规则风险模型的稳定接口，同时接入项目内已经训练完成的综合风险模型权重。

整体链路如下：

```text
工作包 A：多源环境数据与通航情况数据
        ↓
工作包 B：综合风险预测与 RiskFrame v2 输出
        ↓
工作包 C：最优航线规划、速度修正、ETA 与动态重规划
```

工作包 B 不直接生成航线，而是输出路径规划所需的风险代价基础。工作包 C 可以据此判断哪些网格风险高、哪些区域不可通行，以及不同环境条件下船舶速度应如何折减。

## 2. 与工作包 A 的衔接

工作包 B 正式要求工作包 A 提供 12 类基础数据：

- `land_sea_mask`：陆海掩膜，用于判断不可通行陆地区域。
- `ocean_current`：海流数据，用于描述流场对航行的影响。
- `sea_ice_concentration`：海冰密集度，用于描述冰覆盖风险。
- `sea_ice_drift`：冰漂速度与方向，用于描述浮冰移动风险。
- `sea_ice_edge`：冰缘信息，用于描述冰区边界风险。
- `sea_ice_thickness`：海冰厚度，用于描述船舶破冰阻力与结构风险。
- `sea_ice_type`：冰型信息，用于区分不同冰况类型。
- `temperature`：温度信息，用于辅助判断结冰、低温与设备适应性风险。
- `visibility`：能见度信息，用于描述航行观测风险。
- `water_level`：水位信息，用于辅助判断浅水、搁浅与潮位变化风险。
- `wave`：浪高信息，用于描述风浪对航速和安全性的影响。
- `wind_field`：风场信息，用于描述风速、风向及其对船舶操纵的影响。

在此基础上，工作包 A 可额外提供 `vessel_traffic` 通航情况数据。该数据对应变量为 `vessel_traffic_risk`，表示航道通行拥挤度、通航活跃度或由模拟通航情况模型生成的实时通航风险特征。

由于北极航道历史 AIS 和通航统计数据获取受权限、覆盖范围和时间跨度限制，工作包 A 中引入通航情况模拟数据具有必要性。该模拟数据不是替代真实 AIS，而是在真实历史数据不足时，为综合风险模型提供接近实时输入形态的通航情况特征，使工作包 B 在未来接收真实实时通航数据时仍能保持接口和变量结构一致。

## 3. 与工作包 C 的输出契约

工作包 B 对工作包 C 的正式输出严格保持 `RiskFrame v2` 字段，不因模型升级或通航情况输入增加而改变接口。正式输出字段为：

- `risk_score`：综合风险分值，范围为 0 到 1。
- `risk_level`：风险等级，用于快速区分低、中、高风险区域。
- `hard_mask`：硬约束掩膜，表示陆地、禁航区或不可通行区域。
- `confidence`：置信度，表示当前风险结果的数据可靠程度。
- `environment_speed_factor`：环境速度折减系数，供工作包 C 计算航速、ETA 和路径代价时使用。

模型诊断、训练评估、权重哈希、可选通航情况使用状态等内容只写入说明文档、模型清单或运行报告，不写入正式 `RiskFrame v2` payload。这样可以保证工作包 C 不需要额外修改字段解析逻辑。

## 4. 最终模型权重

最终模型权重已经随工作包 B 放入以下目录：

```text
models/final_comprehensive_risk_model_v1/
```

该目录包含三类模型资产：

- `final_comprehensive_risk_model_general_arctic_routes.joblib`
- `final_comprehensive_risk_model_offshore_murmansk_to_offshore_dikson.joblib`
- `final_comprehensive_risk_model_tromso_to_svalbard.joblib`
- `manifest.json`

其中 `manifest.json` 记录模型版本、校准状态、文件大小、SHA256 校验值、C 端输出字段和已有评估摘要。代码通过 `verify_final_model_assets()` 校验模型文件是否完整，避免权重文件缺失、被替换或损坏后仍被误用。

对应配置文件为：

```text
configs/models/final_comprehensive_risk_v1.json
```

该配置标记为：

- `model_version`: `final_comprehensive_risk_model.v1`
- `calibration_status`: `trained_internal_validated`
- `formula_version`: `deterministic_environment_components_plus_vessel_traffic_v1`

## 5. 通航情况输入策略

通航情况数据采用可选融合策略：

```text
optional_vessel_traffic_policy = optional_blend_if_present_v1
optional_vessel_traffic_weight = 0.08
```

含义如下：

- 如果工作包 A 提供 `vessel_traffic_risk`，工作包 B 会将其作为轻权重风险补充项参与综合风险计算。
- 如果工作包 A 没有提供 `vessel_traffic`，工作包 B 不会报错，仍按 12 类基础环境数据正常生成风险场。
- 通航情况只影响 `risk_score`，不会改变 C 端输出字段结构。

该处理方式兼顾两点：一方面保留通航情况对航道拥挤和通行活跃度的影响，另一方面避免因历史 AIS 数据难获取导致 A→B→C 正式链路中断。

## 6. 时间序列要求

工作包 B 的时间语义由工作包 A 提供的 `RunContext` 和 `PreparedWindow` 决定。B 不根据文件名猜测时间，也不自行编造未来时间，而是对 A 提供的标准化逐小时窗口进行风险计算。

该机制能够支持导师提出的多时效要求：

- 全航程时间尺度：用于形成整体参考风险场，为全局参考航线提供基础。
- 24 h 到 72 h：用于识别未来主通道和中短期风险变化。
- 0 h 到 24 h：用于滚动优化动态航线。
- 0 h 到 6 h：用于实时可执行航线，其中可细分为 0-2 h 高可信执行区、2-4 h 推荐航行区、4-6 h 预测航行区。

需要注意的是，B 的职责是对输入窗口逐帧计算风险。具体能输出多少小时，取决于 A 侧已经准备好的有效数据窗口。

## 7. 已有评估结果

当前模型资产清单中记录的两条航线评估摘要如下：

| 航线 | 样本数 | 平均 RMSE | 平均 MAE | P90 覆盖率 | 通行性准确率 |
|---|---:|---:|---:|---:|---:|
| 摩尔曼斯克外海至迪克森外海 | 12 | 0.001020 | 0.000881 | 1.000000 | 0.833297 |
| 特罗姆瑟至斯瓦尔巴 | 12 | 0.000905 | 0.000364 | 1.000000 | 0.815260 |

该结果说明当前模型在已有内部样本上能够稳定输出连续风险场，并能以统一格式服务后续路径规划。但高风险样本数量仍然偏少，因此极端高风险识别能力需要在后续更多真实极端样本中持续回测。

## 8. 使用方式

安装基础依赖后，运行常规测试：

```bash
python -m pytest tests/unit/test_service.py tests/contract/test_bc_contract.py
```

如需加载最终模型权重，还需要安装可选依赖：

```bash
pip install joblib scikit-learn
```

校验最终模型资产：

```python
from arctic_route_risk.modeling import verify_final_model_assets

manifest = verify_final_model_assets()
print(manifest.model_version)
```

构建风险场时，工作包 B 仍通过标准服务入口接收工作包 A 的 `PreparedWindow`，输出工作包 C 可用的 `RiskFrame v2`。

## 9. 交付结论

当前工作包 B 已完成以下交付目标：

- 保持 A→B→C 正式接口不破坏。
- 接入项目内已训练综合风险模型权重，并提供模型清单和哈希校验。
- 支持通航情况数据作为可选输入，增强对实时航道通行情况的表达能力。
- 输出字段严格符合工作包 C 的路径规划输入要求。
- 文档明确说明模型作用、输入数据、输出字段、时间语义和已知限制。

因此，该版本可作为工作包 B 的最终交付基础继续与工作包 A、工作包 C 联调。
