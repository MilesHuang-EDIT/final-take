# 本地旁白

用 Final Take 自带的 `scripts/voiceover.py`。用户只需看稿、听声音和核对样段。下面的命令和项目记录由制作方处理。所有命令从 Skill 根目录运行，项目 JSON 可放在其他目录。每个项目同一时间只做一个写入操作。

## 先定来源，再决定是否加载模型

- 保留真人口播、用户已提供配音、仅做字幕或静音，跳过合成。字幕中英同屏不代表需要两条旁白。仅需听参考时，优先播放已有且有权展示的样例。
- 合成时先用本片一段有代表性的短句，建议 8–12 秒，优先覆盖专有名词、转折和动作。已有个人默认时先提议一个声音，用户要求比较时再加同语言的常用声音。没有偏好时每种语言选两个有明显区别的候选。用户指定音色可跳过比选。不要把试音文件直接剪进成片。
- 将试音稿、语言、具体候选和用途一起展示，得到明确合成授权才生成。选声后列出正式稿、版本、声音和样段范围，可在一轮同时取得样段与全片的明确许可。只许可其中一项就只登记这一项。完整合成仍等动态样段通过。用户原话和来源由制作方如实登记，程序只能检查记录一致性，不能判断回复的真实意图。
- 未授权合成，继续原声或文字工作稿，不能假装完成约定的配音。只有试音的委托不启动镜头流程。试音结束改用原声时保留 trials 记录并关闭 active，不留正式轨道或过期的音频关联。旧项目在独立副本存档既有授权，迁移到新结构时用现有真实许可逐项核对范围，不能把旧单声授权扩大到新稿、新声音或新用途。

## 设备、安装与模型

如 Skill 根目录已有本机配置 `voice-runtime.local.json`，先核对其中的 python 路径、HF_HOME 和 ffmpeg 路径，按需复用已安装的环境。仅给本任务设置环境变量。配置中不存放凭据。

在独立 Python 3.12 环境操作。用该环境的 python 运行以下命令。Apple Silicon 原生进程优先 mlx，Windows、Linux 和 Intel Mac 可评估 torch。只用 Qwen3-TTS。先运行 doctor 查看架构、内存、剩余空间、依赖、模型目录与下载估算。探测失败的字段会留空。先查缓存，避免重复下载。按需安装所选依赖，说明下载量和位置，用户委托后才下载。

```sh
python scripts/voiceover.py doctor --backend mlx --model 0.6B
python scripts/voiceover.py prepare --backend mlx --model 0.6B
```

- 使用 doctor 给出的 install 命令安装该后端。prepare 只下载指定规格到 Hugging Face 缓存，可用 HF_HOME 设置共享目录。离线用户也可设置 FINAL_TAKE_QWEN_ROOT，将模型放在其下以仓库末段命名的子目录。下载失败保留已完成片段，不能改用其他引擎或上传稿件。
- **中英文试音、样段、全片默认使用 0.6B CustomVoice。** 不填 instruct，不把吸气、轻笑、叹气等表演提示写进台词或发音表，不另加这类音效。按原文和正常标点朗读。试音比较音色时固定文稿与读法。只在用户明确要求语气控制时才提议使用 1.7B CustomVoice，不能因片型、设备性能或已有缓存自行切换。按实际语感选，不默认两种语言共用一个人声。

### 个人选声

用 `python scripts/voiceover.py voices` 读取 Skill 根目录的 `voice-preferences.local.json`。该文件只在本地使用，未配置时每种语言先提议两个候选。每种语言的 default 是首选，regular 用于常规比较，backup 按需提议，blocked 禁止推荐或生成。notes 为复听提示。合成结果不理想时先复听，不能自行换声或更换模型。

0.6B CustomVoice 配置省略 voice 时，plan 会显示实际默认音色。展示计划时写明音色和相关复听提示，保留用户对具体方案的授权步骤。已指定音色的项目不自动换声。默认音色变化导致计划中的实际音色改变时，旧授权失效。个人偏好不会覆盖其他规格、真人原声或现有录音文件。

- 明确要设计全新音色才用 `--mode design --model 1.7B`，轨道 mode 为 design，instruct 给完整音色描述。逐段设计可能漂移，正式使用前核对一致性。
- 明确委托且有声音本人许可才用 `--mode clone` 对应的 Base，轨道 mode 为 clone，填写项目内 ref_audio、准确 ref_text 与 consent_source。授权时说明参考声源、许可用途及范围。替换参考音频后需要重新核对。禁止用不明来源的音频。design 和 clone 不填预设 voice。克隆与 0.6B 均不接受 instruct。可选模式需先完成当前设备实测。

## 项目记录

复制 [模板](../templates/handoff.json) 后，在项目目录为每种语言各准备一份 [朗读稿](../templates/voice-script.json)。下例仅说明结构，不能作为用户授权。试音阶段只保留 trials，tracks 为空并设置 trial_only 为 true。正式阶段设为 false。名字用字母、数字、下划线或短横线，首字符为字母或数字。

```json
{
  "active": true,
  "trial_only": false,
  "trials": {
    "tryA": {"script_file":"short.json","language":"Chinese","voice":"Vivian","backend":"mlx","model":"0.6B"}
  },
  "tracks": {
    "zh": {"script_file":"zh.json","language":"Chinese","voice":"Vivian","backend":"mlx","model":"0.6B","sample_ids":["a"]},
    "en": {"script_file":"en.json","language":"English","voice":"Aiden","backend":"mlx","model":"0.6B","sample_ids":[]}
  }
}
```

以上是顶层 voiceover 字段的值。第二个候选使用另一个试音 ID。sample_ids 按稿件顺序指定样段覆盖的句子。首轮只展示一种语言时，另一轨填空数组。若用户需要分别确认完整的中英文动态样段，分别保留两份项目记录，各走一次样段确认。脚本内的路径以项目记录所在目录为基准。旧 gates.voice 不与新方案混填。

```json
{
  "pronunciations":{"J6015":"J sixty fifteen"},
  "segments":[
    {"id":"a","shot":"shot-001","text":"Meet the J6015.","target_ms":2400,"pause_ms":300},
    {"id":"b","shot":"shot-002","text":"What's next?","spoken":"What’s next?"}
  ]
}
```

原稿 text 保留给字幕。发音表按字面、区分大小写、长词优先一次替换，避免使用过短的通用词。逐句 spoken 覆盖发音表。只向引擎传最终朗读文本。target_ms 是本句允许的发声时间，0 表示不限。pause_ms 是句后另加的停顿。未指定 model 时使用 0.6B。明确选用 1.7B 时也默认留空风格指令，获准的逐句 instruct 可覆盖轨道指令。分镜先用试音估时，实际音频生成后以实测为准。操作教程优先保留跟做时间，超时时调整镜头留白或取得改稿许可，不强压语速。

## 执行与检查

对每个用途分别执行 plan，展示对应的实际内容。登记时复制 plan 返回的完整 digest 和真实的用户回复、出处。下方是命令格式，禁止把示意参数当成确认。一次授权覆盖样段与全片时，两份 plan 都须对应该回复。脚本更新同一份项目 JSON。

```sh
python scripts/voiceover.py plan project.json trial tryA
python scripts/voiceover.py record-approval project.json trial tryA --digest "<本次摘要>" --reply "<用户原话>" --source "<确认出处>"
python scripts/voiceover.py render project.json trial tryA
```

- 样段将上面的 trial tryA 换为 sample zh。全片对应 full zh 和 full en。render 先检查本次 voice，再检查相应制作阶段。默认只读取本地权重，按句处理，单轨结束退出释放模型。授权不同用途时，voiceover.request 指向最近登记或生成的用途与轨道，便于单独运行 check_stage.py 复核。
- 每次生成内部待审 WAV、逐句文件和同名 JSON 时间表。只把审听通过的输出交给用户。start_ms 是相对本条干声的句首，duration_ms 含模型自身首尾空白，over_ms 为超出目标的时间。关键字动作需实际试听定位。原生工程保留干声分轨和可编辑字幕，防止与合并轨重复播放。按[声音流程](motion-and-sound.md)安排混音。
- 改稿后先对比差异，核对授权，再 render。未变句复用原文件，同一句需重演时加 `--redo b`。影响样段的修改回到样段，重要结构变化回到分镜。中断后保留完成的句子，重跑补齐。换模型版本或环境需复测，若需要统一重做则指定涉及的句子。若缓存损坏，核对文件后指定重做。
- 真实导出后先在 gates.sample 登记 file、version 及 audio_intent，再执行 bind。每个使用合成声音的 final_exports 项填写 voice_track 及 voice_language（Chinese 或 English），--export 与该项 file 完全一致。另有仅原声、用户已提供旁白或无旁白的有声版本，填 voice_source 为 original、provided 或 none 及 voice_source_agreement 约定出处。静音版按原有静音约定验收。

```sh
python scripts/voiceover.py bind project.json sample zh
python scripts/voiceover.py bind project.json full zh --export zh.mp4
python scripts/voiceover.py bind project.json full en --export en.mp4
```

bind 只登记实际剪入的声音，无法分析视频里是否真的听到该内容。先确认工程用轨，再按[交付验收](delivery-qa.md)完整同步审听。将 bind 返回的 voice_inputs 对象原样记入该次 reviews 项的 voice_inputs，保留原始审听证据。样段运行 show-sample，确认后运行 full，全部语言与画幅完成再运行 deliver。改声后须重新导出和审听，禁止重新绑定旧片冒充新版本。

## 送出旁白前的自审

### 选声与语速

- 使用 `python scripts/voiceover.py voices --language Chinese` 或 `--language English` 查看本次建议。已有个人配置只选默认，用户要求比较时加 `--compare` 提议同语言的常用音色。无配置给两个候选。每个候选的实际合成仍按已确认的稿件和用途执行。
- 原速生成。先听整段，再找多余首尾空白、过长的句中停顿或句间间隔。按听感选择安全修整点，保留语义停顿和正常呼吸。脚本显式指定的句后停顿按已确认方案处理。修整后重新合并并复听。节奏合适就直接使用原速。仍偏慢且其他项目通过时，才提供同一录音的 1.12× 保持音高对比。不能因镜头超时就自动提速。
- `compare-pace` 仅处理当前已审的合并 WAV，使用本地 FFmpeg，可用 `--ffmpeg` 指定程序路径。速度对比只用于试听，保留原文件、正式轨和时间表。用户确实选用提速时，按确认的节奏在主工程中处理正式轨，复核动作和时长，重新审听最终混音。试音不能当正式轨。

### 实听与放行

1. `render` 和 `compare-pace` 输出标为 `internal_review`，只供内部复听。制作方逐版以正常播放速度听完整文件，对照 spoken 逐句核对首尾字、型号、数字、口音和重音、增漏字、重复、语速、停顿、衔接、异常吸气或笑声、音色漂移、爆音和失真。合并轨需听句间接点。原始录音、修整稿和提速版各自复听。
2. 发现问题时记录 rejected。先在已有授权范围内修整或只重做问题句，再复听当前版本，不能通过换音色、改词或上交问题版本来跳过自审。无法直接听到、未能完整覆盖或没有可靠记录时标为待审，不交给用户代验。检查脚本只核验记录与版本的一致性，无法替代听觉判断。
3. 每份实际审听记录存为项目内独立 JSON。照抄本次内部输出的 review_id、sha256，写明 method（`direct_audio_review` 或 `human_audio_playback`）、coverage（`full`）、reviewer、source_ref（可追溯的原始试听出处）、result（`passed` 或 `rejected`）。pace 用 `natural`，只有排除其他问题并处理停顿后仍慢的原速版用 `slow_after_pause_check`。segments 是以全部段落 ID 为键的对象，每段填写 timecode、pronunciation（读音和完整性）、pacing（停顿和衔接）、artifacts（异常声音和音质）四项实际观察。不得从波形、转写、自动分类或播放器进度推断已听。
4. 下面以试音为例。样段和全片用相应的 purpose 与轨道名。每次发送前执行 `show-voice`，只发送该次检查返回的文件。试听页和下载包逐条检查，不附带未审版本。用户确认偏好与制作方自审分开记录。

```sh
python scripts/voiceover.py record-review project.json trial tryA --evidence reviews/tryA.json
python scripts/voiceover.py show-voice project.json trial tryA
```

原速处理后仍偏慢时才执行以下步骤。第一步完成后停下，听完加速版并写新的实际审听记录，才能执行后两步。

```sh
python scripts/voiceover.py compare-pace project.json trial tryA
python scripts/voiceover.py record-review project.json trial tryA --faster --evidence reviews/tryA-112.json
python scripts/voiceover.py show-voice project.json trial tryA --compare
```

更改稿件、语音、剪点或音频内容后，不可沿用旧版记录。每条正式干声在视频绑定前必须通过审听。绑定后仍需对每个实际导出完成全程同步音画审听。

### 保留干声的停顿修整

风格指令留空时，模型仍可能生成非台词声音。送出候选、样段和成片前逐句听首尾、句间及衔接。合成旁白中明显突兀的吸气、轻笑或叹气，默认在不损伤字音时做局部修整，和台词重叠时在授权范围内只重生成对应句并复听。保留原始干声，不按固定时长切除，不把这条规则套用到真人原声或用户指定保留的表演。若需修整，在试音或正式轨道的 edits 中按段落 ID 登记参数。例子为 `{"a":{"source_sha256":"原始 clips.a.sha256 的完整值","trim_start_ms":120,"trim_end_ms":0,"gain_db":2.5}}`。明确听到句中静音过长时，可补充 `pause_cuts_ms`，例如 `[[2400, 2500]]` 表示只删除原始句内 2400 至 2500 毫秒的低电平区间。时间按原始 WAV 计算，区间必须按序、互不重叠，切口两端保留余量。不要照搬示例数字。仅在该项目需要时填写，增益单位为 dB，按实际响度和峰值选择。重新 render 直接复用原始 WAV，输出独立修整片段与合并轨，保留原始文件。重做合成前移除旧修整参数，新干声须重新听。时间表 file 指向这一版应使用的片段。修整后复听首尾及前后句，重核时长和对应样段或导出。
