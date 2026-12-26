# 翠玉麻将 · 数据包版

适用于 Minecraft Java 版 **26.2**。摆一张麻将桌，最多四人同玩，空位由电脑补齐。无需 Fabric。此仓库独立维护数据包版，模型和贴图来自 JadeMahjong 1.3.4，原作贡献者为 [YSyanji](https://github.com/YSyanji) 和 [ex55kk](https://github.com/ex55kk)。

## 下载和安装

1. 下载 [数据包](https://github.com/YSyanji/JadeMahjong-Datapack/raw/refs/heads/main/JadeMahjong-26.2-Data.zip)，放进存档的 `datapacks` 文件夹。
2. 每位玩家下载 [资源包](https://github.com/YSyanji/JadeMahjong-Datapack/raw/refs/heads/main/JadeMahjong-26.2-Resources.zip)，放进游戏目录的 `resourcepacks` 文件夹并启用。
3. 两个 ZIP 都无需解压。重新进入世界或由管理员执行 `/reload`。请勿同时加载翠玉麻将 Mod。

## 开一桌

在主世界找一块 7×7 的平地，站在南侧中央，输入 `/trigger mj set 1`。其他玩家右键坐垫入座。东家右键桌沿「设置」选玩法，点「开局」发牌。

右键选牌再点「出牌」。右键「牌河」查看各家弃牌。输入 `/trigger mj set 15` 查看听牌提示。桌主用 `/trigger mj set 4` 收桌，移除或升级数据包前请先收桌。

| 玩法 | 单局规则 |
| --- | --- |
| 翠玉休闲 | 136 张，可吃碰杠、点炮和自摸。振听与无役只作提示。 |
| 日麻简化 | 必须有役，振听限制荣和。无立直、宝牌和点数结算。 |
| 川麻定缺 | 108 张，自动定缺，禁吃，首家胡牌结束。 |
| 广东自摸 | 136 张，可吃碰杠，只能自摸。 |

目前每个世界同时支持一桌。手牌是共享的展示实体，其他视角可能看到牌面。详见 [使用说明](使用说明.txt)。

## 构建

在 Windows 下安装 Python 3.12 和 Windows PowerShell 5.1。下载本仓库源码并解压，在项目根目录运行 `python build.py`。脚本从 `assets.zip` 读取模型和贴图，调用 `faces.ps1` 生成牌河图标，并在 `成品` 目录生成两个安装包。

本地测试需另备 Java 25 和官方 26.2 服务端文件 `server.jar`。确保 `java` 和 `python` 在 PATH 中，在独立的项目目录运行 `.\check.ps1`。测试会重建 `jade-test` 测试世界，请勿在该目录存放自己的存档。
