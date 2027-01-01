# Final Take

**用对话剪视频的 Agent Skill。** 发来想法或素材，先选画风、看分镜，再试剪几秒。想改哪里，直接说。

**[三步开始](#三步开始)** · [下载插件 v0.9.0](https://github.com/MilesHuang-EDIT/final-take/releases/download/v0.9.0/Final-Take-Plugin-v0.9.0.zip) · [制作案例](#制作案例) · [动效示例](#动效示例预览) · [画风参考](#画风参考库) · [中英文旁白](#给视频配旁白)

## 宣传片

https://github.com/user-attachments/assets/2ce4d450-0c72-4bb6-b01d-45325952e73e

**[下载 1080p 宣传片](assets/showcase/Final-Take.mp4?raw=true)** · 60 秒 · 60 帧/秒 · [按时间码看剪法](docs/cases.md#宣传片时间码)

打开声音，听听第 30 秒的口播。说一句「剪掉停顿，再加上中英字幕」，同一句英文从 2.4 秒缩到 1.4 秒，语速没变。

## 制作案例

**做一支相机短片，先试哪种片头？** 把素材发给 Final Take，先看两种画风，再决定镜头顺序。点动图可以打开带声音的片段。

| 同一台相机，两版片头 | 换个开场，试剪五秒 |
| --- | --- |
| [![《追光》的电影片名与科技海报并排展示](assets/showcase/choice.webp)](assets/showcase/choice.mp4) | [![把拨盘特写移到分镜第一格，接着试剪拨盘、镜片和整机](assets/showcase/story.webp)](assets/showcase/story.mp4) |
| 给《追光》试个电影片名。再试试科技海报。两版放一起。 | 选电影感。机身特写放最前面，先试剪五秒。 |

**已有视频也可以接着改。** 说出要动的地方，以及希望保留的细节。

| 精剪口播，加双语字幕 | 改副标题，转竖屏 | 交付成片和草稿 |
| --- | --- | --- |
| [![英文口播剪掉一秒停顿，同步显示中英字幕](assets/showcase/retype.webp)](assets/showcase/retype.mp4) | [![副标题改成听见细节，竖版保留完整耳机](assets/showcase/formats.webp)](assets/showcase/formats.mp4) | [![MP4 成片与可编辑的剪映时间线并排演示](assets/showcase/subtitle.webp)](assets/showcase/subtitle.mp4) |
| 身份条往右挪，别挡麦克风。剪掉停顿，再加上中英字幕。 | 副标题改成「听见细节」。再出个竖版，耳机要留全。 | 成片和剪映草稿都要，后面我还要改字幕。 |

[查看五组指令和效果说明](docs/cases.md#五条可以直接改的指令)

## 动效示例预览

选一个动作，告诉 Final Take 它应该在什么时候出现。点预览可打开单条 MP4。

| G01 · 产品标注 | G02 · 定格放大 |
| --- | --- |
| [![相机稍微推近，依次标出取景器和对焦环](assets/showcase/g01-product.gif)](assets/showcase/g01-product.mp4) | [![芯片翻到背面时停住，圆形放大镜对准右上角的触点](assets/showcase/g02-grade.gif)](assets/showcase/g02-grade.mp4) |
| 整机停一下，用两条引线标出取景器和对焦环。 | 翻到背面，停。放大右上角的触点。 |

| T04 · 访谈人物条 | T05 · 章节标题 |
| --- | --- |
| [![嘉宾身份条从麦克风前移到画面右侧](assets/showcase/t04-speaker.gif)](assets/showcase/t04-speaker.mp4) | [![芯片结构四个字缩成左上角标，下方出现旋转的芯片](assets/showcase/t05-chapter.gif)](assets/showcase/t05-chapter.mp4) |
| 把「声音设计师」移到嘉宾右边，给麦克风留出空间。 | 先打出「芯片结构」，再缩到左上角，让出中间的位置给芯片。 |

[查看四个动效的做法和适用场景](references/motion-examples.md)

## 画风参考库

> 用 Final Take 给这段相机素材试试电影感和科技海报。两版放一起，我想先看标题放在哪里。

| 电影感 | 科技海报 |
| --- | --- |
| [![宽银幕相机镜头，右侧浮现暖白色片名追光](assets/showcase/cinema.gif)](assets/showcase/cinema.mp4) | [![斜体 FOCUS 切入，描边字在后方错开移动](assets/showcase/sport.gif)](assets/showcase/sport.mp4) |
| 先看清相机，再让「追光」在右侧轻轻升起。 | 让粗斜体分段切入，后面叠几行细描边字。 |

| 极简产品 | 分步教程 | 作品集 |
| --- | --- | --- |
| [![银色耳机在大字前旋转，底部副标题随之更换](assets/showcase/studio.gif)](assets/showcase/studio.mp4) | [![芯片翻转，蓝色高亮从查看正面滑到翻到背面](assets/showcase/tutorial.gif)](assets/showcase/tutorial.mp4) | [![五张素材卡片排成一行，第一张拨盘特写放大到全屏](assets/showcase/journal.gif)](assets/showcase/journal.mp4) |
| 银色耳机放在大字前面，底部留一句短文案。 | 左边列步骤，右边演示芯片翻面，用蓝色标出当前步骤。 | 五个镜头先排开，第一张放大到全屏，接入正片。 |

[打开五张画风卡，查看提示词和整片能复用的动作](references/style-library.md)

## 三步开始

1. **安装 Final Take。** 用 Codex 桌面端可以[安装 Final Take 插件](docs/plugin.md)。用其他支持 Agent Skills 的客户端，可以[按客户端安装 Skill](docs/getting-started.md#1-怎样安装并开始)，也可以把下面这句话发给它。

   ```text
   请从 https://github.com/MilesHuang-EDIT/final-take 安装 Final Take。SKILL.md 在仓库根目录（路径 .），请按当前客户端的方式安装整个目录，目录名用 video-workflow-guide。
   ```

2. **说你要做什么。** 有素材就把能访问的文件或链接一起发来。下面是一句可以直接改的例子。

   ```text
   用 Final Take 做一支 30 秒的中文横版相机短片。我有拨盘、镜片和整机三段素材。先用整机镜头试两版片头，电影感和科技海报各一版。
   ```

   已经说清的内容会直接带入。有合适且获准使用的背景音乐，可以一起发来。没有提供时，Final Take 会问你要不要加背景音乐。脚本需要合成旁白时，会单独征求你的确认。

3. **看一段再决定。** 每条视频都由 video-shotcraft 设计镜头、转场和动效。新片会先给你看 2–3 个可播放的动效示例，比如一次后拉或文字揭示。你只要说喜欢的感觉，Final Take 会用你的素材做进样段。先确认本片的实际静态画面，再核对分镜和可播放的动态样段，之后才制作全片。样段是一小段可以播放的试做视频，确认字幕、节奏和声音都合适之后，再按你的要求继续做全片。

你也可以先说「我只有一个想法」或「我还不知道用横版还是竖版」，让 Agent 根据目标给建议。素材可以混着发，Agent 会在工作副本里整理。首次安装从这一个 Skill 开始，剪映及其他制作工具根据任务需要再安装。

## 已经录完了？直接说要改什么

**精剪口播**

```text
用 Final Take 精剪这期口播。我有原视频和 SRT 字幕。去掉口误和明显停顿，保留原声和讲解顺序，交 MP4 和可编辑剪映项目。
```

**继续改剪映草稿**

```text
用 Final Take 继续剪这个剪映草稿。先在副本上调整第二章的字幕和原声音量，给我看改过的片段再定稿。我用的是剪映专业版桌面端。
```

## 最后会拿到什么

| 你想要的结果 | 可以约定的交付 |
| --- | --- |
| 先验证方案 | 一个可播放的短样段，用来检查画面和节奏 |
| 发给别人看或上传平台 | 按约定尺寸、语言和音轨导出的 MP4 成片 |
| 自己或团队还要继续修改 | 可编辑工程，说明怎么打开、哪些内容可改，以及在目标应用里实测过什么 |

只需要 MP4 时可以直接说。要继续在剪映里改字、换素材或调声音，就补一句「需要可编辑剪映草稿」，并告诉 Agent 你用哪个版本或平台。[剪映草稿怎么交接](docs/getting-started.md#拿到成片或剪映草稿后怎么检查)

## 制作流程

你先选静态画面，再核对分镜，最后看最关键的一段怎样动起来。每条视频由 video-shotcraft 设计镜头，OpenMotion 等工具可负责制作。样段发来前，Final Take 会先看音乐推进和动作能否配合，并检查闪字、回弹和遮挡。成片交付前，每个画幅、语言版本都要从头播到尾。有声音的版本会单独记录试听结果。重新导出且内容有变的预览会再发给你确认。

![Final Take 制作流程图。新片先确认目的、规格、素材和预览。已有片直接从指定改动开始。](docs/workflow-map.png)

## 给视频配旁白

插件不含语音模型。首次需要合成时检查本机环境和模型缓存，经确认后按需下载。Apple Silicon 上的 MLX 4-bit 默认模型约 1.7 GB，依赖另计。保留原声、导入录音或只做字幕时跳过安装。其他平台的 Torch 后端尚未完成真机验证。

可以保留实拍原声、导入自己的录音，或由 Final Take 在本机用 Qwen3-TTS 合成。只在需要合成时准备运行环境和下载选定的模型。模型独立于插件，其他项目可以复用。

> 给这支产品片做中文和英文两个版本。用开头两句分别试两种声音，先听哪个自然。型号按我给的读法念，字幕保留原拼写。

中英文旁白默认使用 Qwen3-TTS 0.6B CustomVoice，风格指令留空。有个人偏好时每种语言先用默认音色，想对比时再加常用音色。没有偏好时提供两种候选。Final Take 会列出试音台词和候选声音，得到同意后再生成。制作方先听完每一版，发现错读、异常吸气或拖音就先处理再复听。先保留原速、修整多余停顿，仍偏慢才提供 1.12× 对比。未经自审的旁白不发送。已有指定声音可以跳过试音，直接确认朗读稿、声音和使用范围。分镜里会标出每段大约需要多久，样段里可以听到真实的配音和混音。只改某一句时可以保留其他录音。只想要双语字幕，也可以只用一条原声。

## 更多说明

- [第一次使用](docs/getting-started.md) 汇总入门示例、素材准备、逐步确认、修改反馈和常见问题。
- [风格参考库](references/style-library.md) 提供五个可播放的画风样片及对应的提示词、主镜头和全片可复用动作。
- [旁白制作](references/voiceover.md) 说明本地试音、双语配音与单句修改。
- [按需安装入口](references/install-on-demand.md) 适用于会话明确提示缺工具时。
- [工作流程](references/workflow-guide.md)、[已有视频精剪](references/editing-workflow.md) 和 [交付验收](references/delivery-qa.md) 是详细的执行参考。

Final Take 基于 [Agent Skills 开放标准](https://agentskills.io/specification)。本仓库的工作流与检查脚本采用 [MIT License](LICENSE)。[宣传片、示例及第三方素材](docs/cases.md#素材与使用范围)不在 MIT 授权范围内。
