# GTNH 配方查看器（中文）

给 GTNH 2.9 用的网页版配方查询工具，物品与流体名称均为简体中文。
原先常用的深寒社区合成表（shgt.online:11451）下线且未开源，本项目用开源组件重新搭了一个可自托管的替代品。

## 在线使用

部署在 Cloudflare Pages 上，打开网页即自动加载配方数据，无需手动选文件。

## 数据来源与管线

1. 用 GTNH 官方 fork 的 RecEx（1.1.6）在中文客户端里导出全部配方 JSON。
2. `convert.py` 把 RecEx 1.1.6 的导出格式转换成查看器 lib 的旧格式：
   `python3 convert.py <recex-export.json> recipes-converted.json fluid-map.json`
3. 流体中文名补全（`gen_fluid_map.py`，在汉化仓库所在机器上运行）：
   RecEx 导出的流体名只有约 27% 有中文，本脚本从 GTNH-UCN/Translation-of-GTNH 的
   `GregTech.lang`（Material 词典）与全部 zh_CN.lang 的 `fluid.*` 条目、裂化流体命名规律等
   生成 `fluid-map.json`（1,032 条），补完后流体中文覆盖率 98.9%（1,418 / 1,434 种）。
   仍未补上的 16 种多为装罐机的占位流体与个别新材质（dubnium 等），欢迎 PR 补名。
4. 配方 JSON 约 124 MB；网页版只保留 GT 机器配方（`make_site_data.py`），
   56 MB、gzip 后约 3.6 MB（`recipes.json.gz`），放在站点根目录，
   查看器打开时自动下载、解压、解析。

## 查看器

`viewer/` 是 konradmoesch/gtnh_recipe_tools 的源码副本，本项目的改动：

- 打开网页时自动 fetch 同源的 `recipes.json.gz` 并用 flate2 解压加载（原版只能手动选文件）；
- 加载状态提示为中文；
- 内嵌子集化的 Noto Sans SC 字体（egui 自带字体没有中文字形，不嵌会全是方框）；
  字形集 = 汉化仓库全部中文词条用字 + 配方数据中出现的字符，约 1.2 MB；
- 搜索先走子串包含匹配（覆盖绝大多数真实查询），未命中再用 jaro-winkler 模糊匹配，
  并在首个命中处短路；表格行改为直接下标访问（原版每行 `iter().nth()` 是 O(n)）；
- Cargo 依赖增加 `ehttp`（wasm）与 `flate2`。

`site/` 是已构建好的静态站点（release WASM + `recipes.json.gz`），可直接部署。

## 部署（Cloudflare Pages）

本仓库已关联 Cloudflare Pages 的 Git 集成：生产分支 `main`，构建命令留空，
构建输出目录填 `site`。注意 Pages 单文件上限 25 MiB，这正是配方数据必须 gzip 的原因。

本地重新构建查看器：

```bash
cd viewer/gtnh-recipe-viewer
trunk build --release   # 需要 trunk 与 wasm32 目标
```

## 已知局限

- 查看器 UI 只能搜 GT 机器配方；导出里的 shaped / shapeless / smelting 等原版配方
  在 lib 中只按原始数据保存，界面里搜不到。
- 搜索是 jaro-winkler 模糊匹配（阈值 0.7），结果偏噪；没有图标，没有 NEI 式物品页导航。
- 浏览器里解析 56 MB JSON 需要几秒（视设备而定），解析期间页面会短暂无响应，属正常现象。

## 致谢

- 查看器与配方 lib：konradmoesch/gtnh_recipe_tools
- 配方导出：GTNH 官方 fork 的 RecEx
- 中文名数据：GTNH-UCN/Translation-of-GTNH 汉化仓库
