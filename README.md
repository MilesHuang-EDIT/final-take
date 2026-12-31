# Final Take

**用对话剪视频的 Agent Skill。** 发来想法或素材，先选画风、看分镜，再试剪几秒。想改哪里，直接说。

**[三步开始](#三步开始)** · [下载插件 v0.9.0](https://github.com/MilesHuang-EDIT/final-take/releases/download/v0.9.0/Final-Take-Plugin-v0.9.0.zip) · [制作案例](#制作案例) · [动效示例](#动效示例预览) · [画风参考](#画风参考库) · [中英文旁白](#给视频配旁白)

## 宣传片

https://github.com/user-attachments/assets/31695f08-de12-477d-8dda-4d38aebce574

**[下载 1080p 宣传片](assets/showcase/Final-Take.mp4?raw=true)** · [按时间码看剪法](docs/cases.md) · 38 秒

安装后，发一句话就能开始。有素材可以一起发。

```text
用 Final Take 帮我做一条视频。
```

## 制作案例

**手里有一段拉花，一段海浪。怎么把它们接起来？** 可以把要求分几次说，每次看完再决定下一步。

| 先试两种画风 | 先剪关键的 6 秒 | 改位置，再转竖屏 |
| --- | --- | --- |
| [![同一段浪头左右对照，勾选电影感并进入分镜](assets/showcase/choice.webp)](assets/showcase/choice.mp4) | [![镜头从咖啡杯推进奶泡，白色泡沫接上海浪和片名](assets/showcase/story.webp)](assets/showcase/story.mp4) | [![片名从中间移到左下，横版与重排片名的竖版并排](assets/showcase/formats.webp)](assets/showcase/formats.mp4) |
| 同一个浪头，试试电影感和运动海报两种画风。 | 选电影感。推近奶泡，让最白的地方接上海浪。先看这 6 秒。 | 片名移到左下。再做一版竖屏，英文分两行，保留浪尖。 |

**已经有片子了？** 把要改和要保留的部分说清楚。

| 只改片名 | 让字幕跟上动作 |
| --- | --- |
| [![耳机继续旋转，主标题改成听见细节，副标题不动](assets/showcase/retype.webp)](assets/showcase/retype.mp4) | [![注奶和拉花依照画面中的操作先后高亮](assets/showcase/subtitle.webp)](assets/showcase/subtitle.mp4) |
| 把「深夜电台」换成「听见细节」，耳机镜头和副标题都保留。 | 字幕写「先注奶，再拉花」。手做到哪一步，就高亮哪个词。 |

[查看五条完整指令与效果说明](docs/cases.md#五条可以直接改的指令)

## 动效示例预览

选一个动作，告诉 Final Take 它应该在什么时候出现。点预览可打开单条 MP4。

| G01 · 产品标注 | G02 · 调色对比 |
| --- | --- |
| [![黄色耳机短暂停住，两条引线分别指向头梁与耳垫](assets/showcase/g01-product.gif)](assets/showcase/g01-product.mp4) | [![海岸公路上滑过分界线，左侧调色后，右侧为原片](assets/showcase/g02-grade.gif)](assets/showcase/g02-grade.mp4) |
| 耳机转到正面时停一下，依次标出头梁和耳垫，再继续转。 | 用同一帧对比调色前后，分界线扫过公路和海水。 |

| T04 · 访谈人物条 | T05 · 章节标题 |
| --- | --- |
| [![人物条在受访者右侧展开，显示本期嘉宾和声音设计师](assets/showcase/t04-speaker.gif)](assets/showcase/t04-speaker.mp4) | [![牛奶入杯四个字缩成角标，下方露出拉花过程](assets/showcase/t05-chapter.gif)](assets/showcase/t05-chapter.mp4) |
| 嘉宾出场时，在右下角放身份条。留几秒读完，再收走。 | 先打出「牛奶入杯」，再缩到左上角，让出中间的操作画面。 |

[查看四个动效的做法和适用场景](references/motion-examples.md)

## 画风参考库

> 用 Final Take 给这段素材试试电影感和运动海报两种画风。用同一帧做对比，我想先看标题放在哪里。

| 电影感 | 运动海报 |
| --- | --- |
| [![冷蓝海浪与暖白色片名](assets/showcase/cinema.gif)](assets/showcase/cinema.mp4) | [![冲浪者和亮黄色斜体标题，底部有横向滚动的赛事信息](assets/showcase/sport.gif)](assets/showcase/sport.mp4) |
| 保留海浪的慢节奏，用暖白色衬线字做片名。 | 粗斜体分两拍入画，把冲浪的人留在字外面。 |

| 极简产品 | 分步教程 | 旅行杂志 |
| --- | --- | --- |
| [![黄色耳机在右侧旋转，左边从头戴式切换到耳垫](assets/showcase/studio.gif)](assets/showcase/studio.mp4) | [![蓝色高亮跟着拉花演示从注入牛奶移到画出花纹](assets/showcase/tutorial.gif)](assets/showcase/tutorial.mp4) | [![沿海公路和浪头交替占据米白跨页的大图位置](assets/showcase/journal.gif)](assets/showcase/journal.mp4) |
| 产品放右边，左边只讲一个细节。 | 左边列步骤，右边放实拍，当前步骤用蓝色标出。 | 用米白留边和砖红地名，把公路和海浪排成跨页。 |

[打开五张画风卡，查看提示词和整片能复用的动作](references/style-library.md)

## 三步开始

1. **安装 Final Take。** 用 Codex 桌面端可以[安装 Final Take 插件](docs/plugin.md)。用其他支持 Agent Skills 的客户端，可以[按客户端安装 Skill](docs/getting-started.md#1-怎样安装并开始)，也可以把下面这句话发给它。

   ```text
   请从 https://github.com/MilesHuang-EDIT/final-take 安装 Final Take。SKILL.md 在仓库根目录（路径 .），请按当前客户端的方式安装整个目录，目录名用 video-workflow-guide。
   ```

2. **说你要做什么。** 有素材就把能访问的文件或链接一起发来。下面是一句可以直接改的例子。

   ```text
   用 Final Take 做一支 30 秒的中文横版咖啡短片。我有拉花和海浪两段素材，想把奶泡接成海浪。先用我的素材试两种画风。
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
