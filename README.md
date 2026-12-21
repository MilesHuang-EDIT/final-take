# Final Take · v0.9.0

**聊一聊，做一条视频。**

> **v0.9.0 新增本地中英文旁白。** 先听一小段，选好声音再配画面。只改一句时，可以保留其他录音。 [下载插件](https://github.com/MilesHuang-EDIT/final-take/releases/download/v0.9.0/Final-Take-Plugin-v0.9.0.zip) · [了解旁白](#给视频配旁白)

告诉 Final Take 你想做什么。它会一步步和你确认，先给你看画面方案和一小段试做视频，满意后再做成片。已经录好的口播、教程或剪映草稿也可以接着改。

**[开始做第一条视频](#三步开始)** · [看动效示例](#动效示例预览) · [选五种画风](#画风参考库) · [观看宣传片](#宣传片)

```text
用 Final Take 帮我做一条视频。
```

安装后就可以复制这句话试试。Final Take 会先问你想做什么，一次只问一步。有素材可以一起发。

## 动效示例预览

同一份素材里，光、胶卷和文字分别能帮观众看懂什么？点开[四个示例的用法](references/motion-examples.md)，可以看到每个主动作、辅助动作和适合复用的场景。

| G01 · 蓝光引向 ETH0 | G02 · 胶卷里的三格抓取 |
| --- | --- |
| ![柔和蓝光沿机身滑到 ETH0 网口](assets/motion-previews/g01-eth0-blue-light.gif) | ![胶卷逐格拆解夹爪动作，最后回到实拍](assets/motion-previews/g02-grasp-filmstrip.gif) |
| 光停在网口，下一镜蓝色网线从同一位置插入。 | 张开、夹紧、提起各停一格，第四格接回完整抓取。 |

| T04 · 字内放映 | T05 · 关键词接力 |
| --- | --- |
| ![镜头穿过造物二字进入硬件实拍](assets/motion-previews/t04-type-window.gif) | ![橙色下划线随着手部操作从对准移到旋紧](assets/motion-previews/t05-keyword-relay.gif) |
| 硬件先在「造物」的笔画里出现，再铺满画面。 | 句子留在原位，阅读重音跟着手的动作走。 |

## 画风参考库

用[五张画风卡](references/style-library.md)选整片的配色、材质与版式。每张卡都有画风提示词、主镜头动作和全片可复用的动效。

| 复古纸张拼贴 | 蓝图工程制图 | 产品爆炸拆解 |
| --- | --- | --- |
| ![复古纸张拼贴](assets/style-previews/retro-paper-collage.gif) | ![蓝图工程制图](assets/style-previews/engineering-blueprint.gif) | ![产品爆炸拆解](assets/style-previews/product-exploded-view.gif) |

| 纸面编辑式数据叙事 | 玻璃拟态 UI |
| --- | --- |
| ![纸面编辑式数据叙事](assets/style-previews/paper-editorial-data-story.gif) | ![玻璃拟态 UI](assets/style-previews/glassmorphism-ui.gif) |

## 宣传片

[下载宣传片](https://github.com/MilesHuang-EDIT/final-take/releases/download/v0.6.1/Final-Take-Promo-V19-4K60.mp4)

https://github.com/user-attachments/assets/6b15fe0d-1243-4ee8-a19c-225699466e71

## 制作流程

你先选静态画面，再核对分镜，最后看最关键的一段怎样动起来。每条视频由 video-shotcraft 设计镜头，OpenMotion 等工具可负责制作。样段发来前，Final Take 会先看音乐推进和动作能否配合，并检查闪字、回弹和遮挡。成片交付前，每个画幅、语言版本都要从头播到尾。有声音的版本会单独记录试听结果；重新导出且内容有变的预览会再发给你确认。

![Final Take 制作流程图。新片先确认目的、规格、素材和预览。已有片直接从指定改动开始。](docs/workflow-map.png)

## 给视频配旁白

插件不含语音模型。首次需要合成时检查本机环境和模型缓存，经确认后按需下载。Apple Silicon 上的 MLX 4-bit 默认模型约 1.7 GB，依赖另计。保留原声、导入录音或只做字幕时跳过安装。其他平台的 Torch 后端尚未完成真机验证。


可以保留实拍原声、导入自己的录音，或由 Final Take 在本机用 Qwen3-TTS 合成。只在需要合成时准备运行环境和下载选定的模型。模型独立于插件，其他项目可以复用。

> 给这支产品片做中文和英文两个版本。用开头两句分别试两种声音，先听哪个自然。型号按我给的读法念，字幕保留原拼写。

中英文旁白默认使用 Qwen3-TTS 0.6B CustomVoice，风格指令留空。有个人偏好时每种语言先用默认音色，想对比时再加常用音色。没有偏好时提供两种候选。Final Take 会列出试音台词和候选声音，得到同意后再生成。制作方先听完每一版，发现错读、异常吸气或拖音就先处理再复听。先保留原速、修整多余停顿，仍偏慢才提供 1.12× 对比。未经自审的旁白不发送。已有指定声音可以跳过试音，直接确认朗读稿、声音和使用范围。分镜里会标出每段大约需要多久，样段里可以听到真实的配音和混音。只改某一句时可以保留其他录音。只想要双语字幕，也可以只用一条原声。

## 制作案例

### 产品片与花字修改

看 J6015 的产品名称和卖点怎样跟着设备镜头出现。

<img src="https://github.com/user-attachments/assets/f5462ef6-f67e-48ef-9c7e-a1cbe09a7cb3" alt="J6015 产品片与花字修改" width="560">

| 教程章节包装 | 口播字幕与 B-roll |
| --- | --- |
| 硬件搭建、连接设备、采集示范，怎样用同一套画面风格串起来。 | 口播讲到使用场景时，怎样接入示例画面。 |
| <img src="https://github.com/user-attachments/assets/f98095b4-44da-4467-b0e5-f1cb055af0a1" alt="SO-ARM 教程章节包装" width="400"> | <img src="https://github.com/user-attachments/assets/3682a595-b6db-4cb3-a7ac-17bbb1788626" alt="Mesh Network 口播字幕与 B-roll" width="400"> |

| 数据卡片动效 | 横竖画幅适配 |
| --- | --- |
| 双机位素材怎样铺成卡片，再收成一叠数据样本。 | 同一支机械臂课程宣传片，横版和竖版分别怎么排。 |
| <img src="https://github.com/user-attachments/assets/509884b8-6221-4800-9f8c-b3d3500fabaf" alt="机械臂数据卡片动效" width="400"> | <img src="https://github.com/user-attachments/assets/823d37dd-bde0-4052-9b8f-c00ec7e07205" alt="机械臂课程横竖画幅适配" width="400"> |

[查看案例说明与时间码](docs/cases.md)

## 三步开始

1. **安装 Final Take。** 用 Codex 桌面端可以[安装 Final Take 插件](docs/plugin.md)。用其他支持 Agent Skills 的客户端，可以[按客户端安装 Skill](docs/getting-started.md#1-怎样安装并开始)，也可以把下面这句话发给它。

   ```text
   请从 https://github.com/MilesHuang-EDIT/final-take 安装 Final Take。SKILL.md 在仓库根目录（路径 .），请按当前客户端的方式安装整个目录，目录名用 video-workflow-guide。
   ```

2. **说你要做什么。** 有素材就把能访问的文件或链接一起发来。下面是一句可以直接改的例子。

   ```text
   用 video-workflow-guide 帮我做一支给新手看的机械臂课程宣传片。横版，中文，大约 1 分钟。我有课程网页、录屏和实拍，想先看几个画面风格。
   ```

   已经说清的内容会直接带入。有合适且获准使用的背景音乐，可以一起发来。没有提供时，Final Take 会问你要不要加背景音乐。脚本需要合成旁白时，会单独征求你的确认。

3. **看一段再决定。** 每条视频都由 video-shotcraft 设计镜头、转场和动效。新片会先给你看 2–3 个可播放的动效示例，比如一次后拉或文字揭示。你只要说喜欢的感觉，Final Take 会用你的素材做进样段。先确认本片的实际静态画面，再核对分镜和可播放的动态样段，之后才制作全片。样段是一小段可以播放的试做视频，确认字幕、节奏和声音都合适之后，再按你的要求继续做全片。

你也可以先说「我只有一个想法」或「我还不知道用横版还是竖版」，让 Agent 根据目标给建议。素材可以混着发，Agent 会在工作副本里整理。首次安装从这一个 Skill 开始，剪映及其他制作工具根据任务需要再安装。

## 已经录完了？直接说要改什么

**精剪口播**

```text
用 video-workflow-guide 精剪这期口播。我有原视频和 SRT 字幕。去掉口误和明显停顿，保留原声和讲解顺序，交 MP4 和可编辑剪映项目。
```

**继续改剪映草稿**

```text
用 video-workflow-guide 继续剪这个剪映草稿。先在副本上调整第二章的字幕和原声音量，给我看改过的片段再定稿。我用的是剪映专业版桌面端。
```

## 最后会拿到什么

| 你想要的结果 | 可以约定的交付 |
| --- | --- |
| 先验证方案 | 一个可播放的短样段，用来检查画面和节奏 |
| 发给别人看或上传平台 | 按约定尺寸、语言和音轨导出的 MP4 成片 |
| 自己或团队还要继续修改 | 可编辑工程，说明怎么打开、哪些内容可改，以及在目标应用里实测过什么 |

只需要 MP4 时可以直接说。要继续在剪映里改字、换素材或调声音，就补一句「需要可编辑剪映草稿」，并告诉 Agent 你用哪个版本或平台。[剪映草稿怎么交接](docs/getting-started.md#拿到成片或剪映草稿后怎么检查)

## 更多说明

- [第一次使用](docs/getting-started.md) 汇总入门示例、素材准备、逐步确认、修改反馈和常见问题。
- [风格参考库](references/style-library.md) 提供五个可播放的画风样片及对应的提示词、主镜头和全片可复用动作。
- [旁白制作](references/voiceover.md) 说明本地试音、双语配音与单句修改。
- [按需安装入口](references/install-on-demand.md) 适用于会话明确提示缺工具时。
- [工作流程](references/workflow-guide.md)、[已有视频精剪](references/editing-workflow.md) 和 [交付验收](references/delivery-qa.md) 是详细的执行参考。

Final Take 基于 [Agent Skills 开放标准](https://agentskills.io/specification)。本仓库的工作流与检查脚本采用 [MIT License](LICENSE)。第三方工具、字体与素材适用各自的条款。
