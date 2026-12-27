# Simon 星舰导演 · Starship Director

**我是 Simon。星舰那期，我是怎么跟 Codex 聊，一步步把它做出来的？**

星舰那期发出去以后，问得最多的是「能发一下提示词吗？」我把当时最有用的几轮对话整理了出来。你可以直接复制，也可以把这套方法装进 Codex，让它在你的电脑上调用 Blender 做镜头。

[先看我是怎么聊的](skills/simon-starship-director/references/conversation.md)　·　[拿走整套提示词](PROMPTS.md)　·　[看实际生成的 3 秒 MP4](showcase/nozzle.mp4)　·　[直接安装](#安装)

![同一个金属喷口从边缘特写连续拉到全貌，脚本实际渲染的起、中、尾帧](showcase/frames.jpg)

上面是一句指令能做出的独立小作品。它有自己的三维模型、灯光、材质和相机动画。你也可以让它拍你自己的模型。**本仓库公开制作方法、Skill 和脚本。** 内置喷口为原创视觉道具，不代表猛禽 3 的实物构造。原片整套星舰工程、录音和音乐不在这里。

## 先给你一段能直接用的

把下面这段给 Codex，换掉第一句里的物件就能开工。没安装 Skill 也能先用它沟通。

> 我想把一只金属喷口拍得像一件值得凑近看的东西。开头只让我看见一条发亮的弧线，第三秒再让我认出它是什么。
> 先看一下我手上有什么素材，没有模型就用 Blender 建。别把整条片都做了，先把这一镜做透。给我能继续改的工程和起、中、尾三张真实渲染图。
> 口沿要看见内外壁，近看和拉远是同一圈金属。中途别突然换机位。哪个部分没有实物依据，单独告诉我。现在只出这三张，先不渲染视频。

我最常用的一句话是 **「这部分留着，只改这里。」** 说完要指给它看，哪一秒、哪个东西、希望看到什么。比如第 17 秒我看晕了，第 35 秒喷口的上半截突然没了。[这里有完整五轮对话，连下一句怎么说也写了。](skills/simon-starship-director/references/conversation.md)

## 安装

需要能操作本地文件的 Codex。真正出图还需要本机 Blender。实测环境为 macOS、Blender 4.5.5 LTS 和 Cycles CPU。脚本用 Blender 自带 Python，无需另装 Python 包或提交云端密钥。

1. 在 GitHub 选 **Code → Download ZIP**，解压后用 Codex 打开这个目录。[GitHub 下载说明](https://docs.github.com/en/get-started/start-your-journey/downloading-files-from-github)
2. 复制下面这句话。只安装到这次打开的项目。想装到自己的创作项目，也可直接将整个 [simon-starship-director](skills/simon-starship-director) 子目录拷入该项目的 `.agents/skills/` 下。
3. 在同一项目输入 `$simon-starship-director`。未识别时检查文件层级并重启 Codex。[Codex 官方说明](https://developers.openai.com/codex/skills/)

```text
先检查本地 skills/simon-starship-director 里的 SKILL.md、两个 Python 脚本和引用文件，简述它们会读写哪些东西。若无异常，把这个目录完整复制到当前项目的 .agents/skills/simon-starship-director，确保里面直接有 SKILL.md。不要覆盖已有版本，不装到全局，不运行脚本，不上传文件。
```

## 装好了，今天想做什么？

**我没有模型，直接给我拍出来。** 这句可以复现上面的无声样片。预留一点时间给本机渲染。机器慢就把长边改为 480，样本改为 3。

```text
用 $simon-starship-director 直接做一条金属喷口的三秒无声短片。用内置喷口，冷暖轮廓光 dusk，reveal 从口沿拉到全貌。横屏长边 960，8 样本，60 fps。先检查三帧，没问题就继续导出 MP4，不用等我回复。给我可编辑的 .blend、视频、参数记录和真实检查结果。
```

**我有自己的模型。** 把文件名替换成你自己的静态 GLB。

```text
用 $simon-starship-director 给当前项目的 wristwatch.glb 拍一组 9∶16 产品镜头。保留表盘材质，用中性银色灯光，侧向环绕。先只出工程和三张图，表冠和表带都不能被切掉。原文件不要动。读不进我的表就先说原因，不要换其他模型。
```

**我正在渲染，怕再跑一夜。** 用于你信任的本地工程。

```text
用 $simon-starship-director 只读检查我的 scene.blend。先告诉我输出尺寸、帧数、请求的渲染设备和可能最贵的三项。区分工程记录和实际运行证据，给我一次只改一个变量的计时方案。不要覆盖工程，不要启动渲染。
```

还可以换成自己的想法。[提示词里有新物件、实物核对、运镜、配音、局部返工和交付的说法](PROMPTS.md)。想手动运行，参见[脚本参数](skills/simon-starship-director/references/production.md)和[慢渲染排查](skills/simon-starship-director/references/review.md)。

## 这套工具能走多远

内置脚本直接生成喷口或载入自包含的静态 GLB，做 1 至 10 秒的无声镜头。其他题材可以让 Codex 按需求编写新的建模脚本。现有 .blend 支持只读检查。精确复刻、复杂动画和整条片的画面与声音，需要在参考和多轮样片的基础上继续做。

## 想聊聊你做的东西？

如果它确实帮你拍出了第一镜，欢迎在右上角点个 **Star ⭐**，下次也方便找到。下载不设门槛。

自己做出东西后，欢迎回原视频评论区，或在仓库的 **Issues** 放一张你愿意公开的截图。告诉我「我想让人看到什么、哪一秒还差一点」。遇到程序问题，请带上 Blender 版本、系统和脱敏后的报错。不要公开私有工程、密钥或联系方式。想一起做一镜，可以在原视频平台私信我一件代表作，和你想一起完成的那一镜。

---

[附录 · 如果好奇第 17 秒为什么会晕，看同一路线的两种相机运动](bonus/README.md)
