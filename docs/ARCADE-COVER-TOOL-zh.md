# Emulation Wii 街机封面工具

## Windows 使用

1. 双击项目里的 tools/Arcade-Cover-Tool.cmd（Python 3.11+、Tk 和 Pillow）。
2. ROM 根目录选 SD READY/roms，或实际 SD 卡的 roms；不要选单个机种目录。
3. 点「下载街机截图」使用 progetto-SNAPS 公开图源；也可以手动选图片目录、截图 ZIP 或 EmulationStation 的 gamelist.xml。
4. 点「扫描并预览」。已匹配会显示实际 Wii 尺寸预览，缺图或有多个候选的 ROM 不会被误配。
5. 点「导出 Wii 封面」。工具会在电脑输出目录新建 Wii-Covers-… 目录。把成品里的 apps/emulation_wii/covers 合并到 SD 卡同一路径；若 Windows 提示同名替换，按需处理。工具不会代为复制或修改游戏数据。

## 内置截图下载

- 内置选项从 [progetto-SNAPS 的 Snap 栏目](https://www.progettosnaps.net/snapshots/) 获取固定的 MAME 0.287 游戏截图完整包（不是 ROM 或更新包）。首次约 499 MiB，下载目标为仓库 E 盘的 build/arcade-cover-cache/。这是一份可重复使用的本地缓存。
- 网络上只下载公共图包，不发送全部或单个 ROM 名称、哈希或用户游戏列表。只显示与本地 ROM 匹配的结果。
- 可以取消后续传；工具只保留已验证的完整分段，未完整下载的文件不会被当成缓存。关闭并重新打开工具会选用已有缓存；它不会到网上自动刷新或写入 SD 卡。
- 图源暂不可用时，可自行下载公开 ZIP 或用 ARRM 补截图、海报，再用「选 ZIP / XML」导入。

## 准备图源

- progetto-SNAPS 的 In Game 或 Titles 截图包可直接作为 ZIP，或选一个解压后的截图目录。
- ARRM/Skraper 导出的 gamelist.xml 可直接用，图片必须在 XML 同目录或其子目录。如游戏列表与图片分开导出，先把图片放到列表旁，并保留相对路径。
- 优先按完整 ROM 相对路径匹配，否则按唯一的 ROM 短名；同短名有多个图片时标出歧义，不自动借用母版图。不保证未知 ROM 可在 Wii 上运行。
- 导出沿用前端原格式：160×208 GX RGBA8，每张 133,120 字节，保留 ROM 扩展名，如 covers/psikyo/dragnblz.zip.gx。预览和导出使用同一张等比缩放的图。

手动导入和本地匹配不会联网；公共截图下载不需要账号，不改 ROM、catalog.tsv、测试状态或已有封面。report.json 包含每款游戏的匹配及导出结果。新生成的测试包应该放在 build/ 下，不提交截图或图包到仓库。

## 命令行

    py -3 tools/arcade_cover_adapter.py --roms "SD READY/roms" --source "H:/Snaps.zip"
    py -3 tools/arcade_cover_adapter.py --roms "SD READY/roms" --source "H:/Snaps.zip" --out build/arcade-covers

省略 --out 只扫描。没有参数时启动图形界面。
