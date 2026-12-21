# 前端路线图：A0 / A1 实施记录

- 修复彩京主机测试漏链 `arcade_route.c`。统一街机路由与目录测试已接入 unittest，默认使用合成数据，不依赖 ROM 或实体 SD。
- Windows 共 24 项通过。另用本机 SD READY 副本验证：目录 1,886 条，1,621 条 MAME／CPS／Neo Geo 路由匹配；仅验证路由，不代表实机可玩。
- Windows 转换器接受整个主题目录，可选 `--system nes`，按原尺寸平铺 `tile=true` 的背景。主题根与 XML 包含路径仍保留越界保护。
- `python tools/preview_theme_pack.py build/theme-carbon-src --out build/roadmap-carbon-a1` 输出单份 EWT1、九个入口的 PNG 背景预览和 JSON 报告。Carbon 的九份配色＋背景相同，转换器如实报告存在但没有渲染的 Logo 等资源。未实现机种换图、色带合成和完整 ES-DE 布局。
- Wii 主题直接读入候选纹理，不再先整份读入再复制。旧纹理保留到候选成功应用；失败时记录原因，冷启动退回默认。按满尺寸 EWT1 计算，避免一份约 300 KiB 的临时缓冲，不是实测整机释放量。
- 使用 `python tools/build_arcade_unified.py` 生成测试载荷；本次未传 `--token-pgm-psikyo`，不发布或部署这份测试 DOL。
- 未修改实体 SD、SD READY、现有游戏库、核心文件或返回配置。下一步是 A2／A3：按机种选择资源及显示标志，搭配原有主题开关与缺图回退。

## Dolphin 回归

- 测试载荷 SHA-256：`d15d26988a48de8429ea3afbc08c7a287391680586e25a7df81082c2617adbde`。
- 两个不同背景正确显示；缺失、损坏主题都回到默认，并分别记录原因。正常、缺失、损坏封面与中文详情翻页回归通过。
- 隔离测试截图在 `build/roadmap-media-shots`。本轮没有验证实体 Wii、转发器或完整机种切换。
