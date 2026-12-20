# Emulation Wii 0.6：详情资料、封面与换肤联调

目标：按 A 看到游戏简介、开发商、发行商、类型、日期和人数；同一目录下预览封面，替换主题而不改变游戏资料。再按 A 启动，保持现有操作。

| 阶段 | 实施 | 验收 |
| --- | --- | --- |
| 游戏资料 | 从 ES gamelist.xml 的 desc/developer/publisher/genre/releasedate/players 导入；按 ROM 路径生成详情文件，在打开详情时才读取。目录 TSV 格式不变。 | 简介换行与翻页；缺资料的条目仍可查看旧详情并启动；同名的跨平台记录不串资料。 |
| 封面预览 | 用同一目录导入两张自制封面，另设坏图和缺图。 | 光标切换带动封面；坏图、缺图回占位，不残留上一张。 |
| 主题替换 | 现有适配器导出 A/B，重启加载。分别验证损坏主题和移除主题。 | 只换 theme.ewt，A/B 画面切换；坏主题和移除均回默认，游戏资料不变。 |
| 真机 | 先跑原生测试和 Dolphin，再动已识别的测试 SD。备份原前端和资料文件，不动模拟器、ROM、存档。 | 纸面计划不算通过：实机应看见两张封面、中文简介以及第二页。 |

本轮不做联网刮削，不虚构商业游戏资料。正式游戏的资料由用户提供的 gamelist 生成；演示简介是自制测试数据。

## 复现验收

在项目根目录先编译 Wii DOL，再运行：

    python -m unittest discover -s tests -v
    python tests/make_media_fixture.py build/media-recheck --font H:/fonts/LXGW-WenKai/LXGWWenKai-Regular.ttf
    python tests/run_media_dolphin.py --dolphin E:/code/wii/Dolphin-x64/Dolphin.exe --fixture build/media-recheck theme-a

把最后一个参数分别改成 `theme-b`、`invalid-theme`、`missing-theme`。测试用独立 Dolphin 配置和虚拟 SD，不会写真实 SD。成功时截图在 `dist/Media-060-*.png`。演示目录包含同名的 FC 和 SFC 条目，资料按 ROM 路径独立归档。

实机验收已通过。SD 日志读回 0.6.0、定制背景、资料载入、简介前后翻页与 FC 启动交接；用户确认封面及显示均正常。
