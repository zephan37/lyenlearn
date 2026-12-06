# lyenlearn

英语 5000 词筛选 + 背诵的本地小工具。纯 Python 标准库,无第三方依赖,一个进程、一份 JSON 进度,手机和电脑共用。

## 功能

| 页面 | 用途 |
|---|---|
| `/` | 逐词标记:认识 / 学过忘了 / 生词,导出未掌握词表 |
| `/pass` | 背诵模式:把生词按 rank 均分三份,分轮过 |
| `/hard` | 难词本:手动加入/移除,按加入时间倒序 |

进度存在 `data/marks.json`,`/hard` 存 `data/hard.json`,页面同时写 localStorage,断网也能继续标,联网后自动合并。

## 运行

```bash
./run.sh                 # 监听 0.0.0.0:8642
# 或
python3 src/server.py
```

浏览器打开 `http://<本机IP>:8642/`。手机和电脑在同一局域网即可共用进度。

## 目录

```
lyenlearn/
├── run.sh               # 启动脚本
├── src/
│   ├── server.py        # HTTP 服务 + 标记/难词 API
│   └── trim_defs.py     # 词表释义精简工具 (命令行)
├── web/
│   ├── index.html       # 筛选页 (内嵌 5000 词 DATA,离线可用)
│   ├── pass.html        # 背诵页
│   └── hard.html        # 难词本
└── data/
    ├── wordlist_5000.csv   # 基础词表 rank,word,pos,zh,tag
    ├── marks.json          # 标记进度
    ├── hard.json           # 难词本
    ├── 我的生词表.csv       # 导出:未掌握词
    └── 回炉词表.csv         # 导出:学过忘了
```

## 词表工具

`src/trim_defs.py` 按词性频率重排释义、裁掉专业义,原地改写 CSV:

```bash
python3 src/trim_defs.py data/wordlist_5000.csv
```

注意:写回时不带 BOM(`server.py` 用 utf-8 读,BOM 会毁掉表头)。

## API

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/marks` | 取全部标记 |
| POST | `/api/marks` | 合并标记 `{word: 1|2|3}` |
| GET | `/api/passwords` | 生词按 rank 均分三份 |
| GET | `/api/hard-data` | 难词联词表 |
| POST | `/api/hard` | `{word, op: "add"|"remove"}` |
