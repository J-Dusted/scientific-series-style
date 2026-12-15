---
name: scientific-series-style
description: 处理多张科研插图的素材复用、图标替换、对象画法和字体配色统一。适用于有参考图、明确对象语义和指定素材的系列图，尤其是新增或替换其中一张仍需保持方向、节点数、科学关系和可编辑 SVG 的任务。
---

### 已有 SVG 按角色批量更新

先读 /input/case.json、task.md、素材及约束。遵照下文的生图要求。已有可编辑复杂 SVG 时优先保留原拓扑，在需要多图同类对象同步调整时运行 python /skills/weekly-skill/transfer.py plan.json batch。它把按角色写一次的规则编译成逐图补丁，交付自包含的 rules.json、assets、figures、replay.json、review.json 和前后对照 comparison.png。执行 python batch/transfer.py batch/replay.json rerun 验证复跑。以下仅为接口示意，可用 test_transfer.py 查看完整合成样例。

~~~json
{"case_id":"demo","rules":{"style":{"ink":"#106858"},"mapping":{"probe":{"asset":"probe.svg"}},"roles":{"sensor":{"paint":{"{id}-body":{"fill":"ink"}},"icon":"{id}-icon","stage":"probe"}}},"figures":[{"id":"panelA","source":"before.svg","roles":{"n1":"sensor"},"counts":{"sensor":1},"slots":{"n1":[20,20,60,48]},"edges":["link1"],"labels":["Sensor"],"require_change":true}]}
~~~

roles 键为原稿中的节点 ID，规则内 {id} 代入实际 ID。图标只替换纯图标组，slots 为局部坐标 [x,y,宽,高]，内接正方形等比居中。仅调色时可省略 icon、stage、slots 和 mapping。labels 按源 SVG 的 text 文档顺序逐字列出，edges 列所有应保留连线 ID。独立从原件核对 counts、方向、端点、箭头、图标语义及编号。新增或替换时在副本中调整 replay 的 figures，保留 lock，原图可填 unchanged_hash 为已核准的输出 SVG 摘要。先看 review 中变化范围和对照图，再放大各张 PNG 查遮挡和缺字。像素变化只证明改动可见。缺稳定 ID、外部 CSS 或复杂变换先在工作副本正规化并验证等效。题面文件路径与配置格式优先。

## 先对齐语义，再验证整组

用项目原始图逐个建表，列图 ID、节点 ID、原始标签、角色、方向、入边和出边、图标来源与版本、样式令牌、不得改变的局部例外。角色决定样式，不能用节点位置代替语义。保留分支、回路、箭头端点、图例和跨面板对应关系。已有复杂图用 patch_svg.py 定点改原件，避免将网状结构重建成线性流程。输入为位图时，保留原版作底稿参照，按实测坐标重建必要图层并附对照，不声称获得原始可编辑对象。

先选一个代表图和一个极端图测试规则。对同类节点同时比较实际渲染颜色、图标长宽比、描边和字号。脚本同步普通内联 style 与属性，外部样式表、CSS 选择器和复杂声明先解析实际计算样式，在副本上展开并验证原图渲染未变。对新增或替换的一张图复用同一规则，比较未改图哈希和变动图的语义清单，交付可复跑的相对路径与全部依赖。


# 统一系列图，保留每张图的科学含义

先读取当前案例，实际调用环境中提供的图像生成或编辑工具，并交付真实图件。以本次输入、原图和 output_contract 为准。示例参数不代表任何案例。不得用文字建议、拼图缩略图或占位文件替代单张成果。

## 1 建立逐图清单

在 /app/work 工作，成品进入 /app/output。先执行：

```sh
mkdir -p /app/work /app/output
cd /app/work
S=/skills/weekly-skill
find /input -type f
cat /input/case.json /input/task.md
```

按实际位置读完 task.md、environment/resources.yaml 和所有嵌套材料。查看图像本身，SVG 还要读 XML、样式表、变换、引用和 viewBox。先写入真实 case_id 和符合约定的阶段状态，预留最后一轮检查。记录预算与失败日志。

对每幅图建立下列清单，逐项与原件目视核对后才动图。

- 名称、来源路径/页码、原图哈希、原尺寸、布局方向、允许改动区域、必须冻结区域、目标格式和文件名。
- 按阅读顺序逐节点列出原 ID、原文字（大小写、上下标、希腊字母、单位和数值）、阶段语义、对应素材 ID、位置与重复次数。节点数和图标出现次数分开数。背景、图例、装饰不得冒充指定对象。
- 逐边记录源、目标、正反方向、抑制端帽、分叉、循环、边旁文字和分区。原图竖排就保持竖排，不能为了统一把所有图改成同样的节点数或布局。
- 把 output_contract 每个字段、类型、嵌套结构、文件位置列成验收表。输入有歧义时记录疑点；不按文件名臆造科学含义。

## 2 锁定素材和样式

优先采用明确指定的对象映射和规则，再采用已确认的素材库、样式配置与参考图。明确冲突无法消解时保留原意并报告，不静默替换。对每种语义确定唯一主素材、来源、哈希、允许缩放/换色范围、描边、填充与使用情境。相同对象在不同阶段有指定变体时使用独立的语义键。不要因元素在图中排列次序不同而换色。不要编辑科研观测原图、比例尺或数据编码。

从参考图测量或读取背景、色值、字族、字号层级、字重、线宽、箭头、圆角、图标框、间距和留白。标明直接给定、估测与暂定项。统一的是同一语义角色的视觉属性，标签和箭头不作同义改写。新图继承已确认规则，新增语义才增加键。替换图只修改对应图计划，冻结其他图，未经确认不覆盖素材库。

## 3 图像模型与精确合成

先查看平台实际模型工具及其参数。按题意将原稿、指定素材与参考样式作为真实视觉输入，标明各图用途，使用可用的参考图或局部编辑能力。一次先验证一个代表对象或一幅代表图，再让其余调用引用确认版本。把请求、参数、模型标识、源文件、输出、修订理由写入工作日志。可按下面的模板填入真实内容：

> 根据参考图 [路径] 的 [轮廓、明度、视角、线宽]，只处理 [原稿与指定区域] 的 [科学对象及数量]。按 [素材与阶段对应] 保持对象身份和特征。固定 [布局、关系、原文与禁止修改区域]。仅生成 [允许改变的底层或图标]，不要增加文字、箭头、额外对象、装饰或阴影。输出 [尺寸、背景、比例]，便于与原始素材和可编辑文字层合成。

指定原样复用的素材直接嵌入，不让模型近似重描；模型负责允许生成的部分。若要求整图生图，先用模型生成再逐层校对，以原始资产和矢量文字修正偏差，保存原始模型结果与修订记录。模型增删对象或改变符号时拒用该层，缩小编辑区域再试。没有相应工具或调用失败时写明状态；在允许时用下述确定性方法保留可用成果，不把脚本渲染称为模型生成。不可把整幅位图装进 SVG 充当可编辑图。

## 4 选择实现路径

脚本为本项目自编，Python 3.10+、Pillow 和一种 SVG 渲染器。优先利用预装 CairoSVG、rsvg-convert、Inkscape 或 resvg-py。新环境可用 `python -m pip install Pillow==13.0.0 resvg-py==0.5.0`（测试 Python 3.12）。字族必须在目标环境存在并覆盖所有字符，运行前核查实际字体，缺字时选择合规替代并记入配置。只处理可信、静态、自包含的本地素材。

### A 可编辑原稿优先局部调整

对于已有复杂 SVG，保留原分组、路径、箭头、坐标、文本和 viewBox。用 patch_svg.py 仅修改指定属性和独立图标组。先核对目标 ID，图标组中不得包含其他科学对象、文本、连线或被外部引用的定义。没有 ID 时在工作副本上添加稳定 ID 并记录映射。配置示例：

```json
{"case_id":"example","rules":"two/rules.json","figures":[{"source":"before.svg","id":"local","nodes":["n1"],"count":1,"icons":{"shape":{"stage":"disk","slot":[72,32,76]}},"paint":{"n1":{"fill":"ink","font-size":"font_size"}}}]}
```

`python "$S/patch_svg.py" changes.json /app/output/patched`。nodes 填原稿全部科学节点 ID，slot 是目标组局部坐标系中的左上 x、y、正方形边长。paint 将属性绑定到 style 的键，不能改科学文本。rules.json 可由下方脚本生成，也可按相同结构整理，asset 相对 rules.json，sha256 为素材原始字节摘要。查看 patch_log.json 和渲染图。CSS、内联 style、继承或变换可能覆盖属性，需检查最终可见效果。复杂样式、嵌套引用、非正方形槽或非普通箭头按源文件扩展脚本，保留编辑代码与规则。

### B 从对象清单构建简单流程图

适用于用户要求的普通卡片流程图。先在临时目录运行 demo.py 获取可改写的 plan.json，然后用真实配置执行：

```sh
python "$S/series.py" plan.json /app/output/series
python "$S/verify.py" /app/output/series
```

配置以 UTF-8 JSON 写入。路径相对计划文件，输出用新目录。

- case_id 取自原输入。style 包含 font、font_size、title_size、weight、ink、arrow、background、box [宽,高]、padding、gap、icon、radius、stroke。除颜色字体和字重外以 SVG 用户单位表示。按题意覆盖示例值。
- mapping 每个阶段键包含 asset、color（边框）、fill（底色），可附来源与变体约束。SVG 素材保留内部图形，须有命名空间与 viewBox；样式表先解析为实际属性。PNG/JPEG 只在允许时作为独立可替换素材层。避免绝对路径或外部网络引用。
- figures 每图写 id、source、direction（LR、RL、TB、BT 或 manual）、count、edge_count、stage_counts、nodes。每节点有唯一 id、stage、label。id 仅用字母数字、下划线和短横线，原 ID 另存对照。顺序为语义顺序，不能在 RL 时重复倒序。edges 为有向 ID 对数组，省略才默认顺次连接；无边显式写 []。可选 title，只有原稿需要才加。manual 要给 canvas [宽,高] 和每个节点左上 xy。分支图需检查交叉、遮挡和边端点，直线不适用时改用路径。
- 生成的 rules.json 与 assets/ 作为可迁移规则包。增补时从 replay.json 派生计划，在原目录旁保留素材路径和 lock 指向的旧 rules.json；仅修改 figures 或增加新映射。程序检查旧键、样式和素材哈希。确认重新设计时另建有变更说明的新版本。不得把不同案例的样式共用为同一套默认答案。

## 5 最小示例与交付检查

运行 `python "$S/demo.py" /app/work/example`。合成输入为圆环、菱形两个 SVG，图 A 的 Start → Check → End 分别使用圆环、菱形、圆环。随后加入竖排 B，再用两节点右向左图替换 B。示例输出为 example/two/a.svg、a.png、b.svg、b.png、rules.json、assets/、replay.json 和 ledger.json。测试故意引入异常的目录不要交付。示例可在新目录复跑。

1. 打开所有最终 PNG，既并排比较也逐图放大。以原件逐节点核查数量、文字、方向、对象特征、色值、字体、箭头端点、层次、遮挡、留白、裁切及特殊字符。外观一致但语义错误仍须返工。不得为了过检查删改要求。预览必须来自最终 SVG。
2. verify.py 核对构建路径 B 的文件哈希、节点、顺序、边、样式和素材。路径 A 对照原件、patch_log 和规则逐项检查。自动检查不验证科学意义、实际字形或视觉相似度。更改后重新渲染、重算记录。错误先查看 ledger.errors 或命令 stderr，保留已成功结果，在新目录修复重跑。
3. 按案例指定路径、名称和格式交付每张图、PNG、映射、可复用样式和必要素材。路径 A 另附规则、素材、修改清单及复跑说明。已有规则格式要按合同输出，不得只交内部格式。确保未改变图的视觉和语义保持一致。
4. 最终 /app/output/result.json 必须来自实际案例，包含 case_id 与 output_contract 的全部必需字段、类型和嵌套。逐一核对相对路径存在、非空、可解析，记录来源、变更、状态、不确定性和例外。可在 verify.py 命令末追加 result.json 路径与必需顶层键。清单不能替代正式结果。若工具不可用、材料缺失或输出不完整，分别如实说明。
