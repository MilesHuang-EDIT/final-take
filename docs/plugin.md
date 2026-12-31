# Final Take 插件

插件提供一个有名字的安装和启动入口。启动提示直接进入 Final Take 的制作流程，独立 Skill 仍可用于支持 Agent Skills 的其他客户端。

## 在 ChatGPT 桌面版试用

1. 下载并解压 [Final Take 插件包](https://github.com/MilesHuang-EDIT/final-take/releases/download/v0.9.0/Final-Take-Plugin-v0.9.0.zip)。
2. 在解压目录运行下面的命令，把随包附带的插件目录添加到本地 marketplace。

   ```sh
   codex plugin marketplace add ./Final-Take-Plugin-v0.9.0
   ```

3. 打开 ChatGPT 桌面版的插件目录，在「Final Take」来源中找到并安装 **Final Take**。如果插件目录没有立即刷新，重新打开桌面客户端。
4. 新开聊天，选中 Final Take，发送「用 Final Take 帮我做一条视频」。首次设置也可以从插件的设置入口开始。没有提供制作目标时，预期先看到「第 1 步 / 共 4 步」和一条目的问题。

想先看片时，选插件里的「打开 Final Take 风格参考库，给我看五张风格卡和动态预览」，也可以直接发送这句话。五张画风卡和四个动效示例都随包提供，可离线查看 GIF。想挑镜头动作时，说「给我看 Final Take 的图形和文字动效示例」。[查看四个动效示例](../references/motion-examples.md) · [查看风格参考库](../references/style-library.md)

主页上的示例会随仓库更新。已发布的 v0.9.0 压缩包保留发布时的预览。要使用主页这组新预览，可以[安装仓库里的独立 Skill](getting-started.md#1-怎样安装并开始)，也可以[从仓库重建插件](#从仓库重建插件)。

如果已添加过旧版的 `final-take` 本地 marketplace 路径，升级时先用 `codex plugin marketplace remove final-take` 移除旧目录登记，再添加上面的新版目录并安装。

这个插件包通过本地 marketplace 安装。制作阶段根据你要做的视频调用当前环境可用的工具。如果你在使用 Claude Code、Cursor 或其他支持 Agent Skills 的主机，可以按 [第一次使用](getting-started.md#1-怎样安装并开始) 安装独立 Skill。

## 使用本地旁白

安装后可以直接说「先给我的产品视频试两种中文声音，暂时不做视频」。首次合成需另外准备模型和依赖，按[旁白制作](../references/voiceover.md)核对文案、音色、用途和本地设备。已有个人选声文件时，升级前保留自己的 `voice-preferences.local.json`，升级后放回 Skill 根目录。公开安装包不包含个人设置。

## 从仓库重建插件

插件使用仓库根目录的 Skill 和引用文件。修改入口规则后，用下面的命令重新打包。

```sh
python3 scripts/build_plugin.py /tmp/final-take-dist
```

[OpenAI 的插件打包与本地安装说明](https://developers.openai.com/plugins/build/plugins)
