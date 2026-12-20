# compare.py 配置

路径相对配置文件所在的文件夹。

```json
{
  "title": "地图小人",
  "mode": "body",
  "height": 360,
  "reference": [0, 0],
  "rows": [
    {"label": "原版", "items": [
      {"image": "hero-old.png", "name": "主角", "pixel": true, "top": 3, "chin": 31, "foot": 97}
    ]},
    {"label": "新图", "items": [
      {"image": "sheet.png", "crop": [0, 0, 200, 500], "name": "主角", "key": true, "note": "合适"}
    ]}
  ]
}
```

| 字段 | 意思 |
|---|---|
| `mode` | `body` 拉到同样身高；`canvas` 用同一个倍数放大，保留原画布位置 |
| `height` | body 模式的身高，像素 |
| `scale` | canvas 模式的放大倍数 |
| `reference` | 拿谁的下巴画红线，写 `[第几行, 第几个]`，从 0 数。只用于 body，需要 top、chin、foot |
| `crop` | 从大图里截一块：左、上、宽、高 |
| `size` | 只用于 canvas：这张图在游戏里的宽、高。高清图必须写，否则按图片像素算 |
| `pixel` | 像素图设 `true`，放大不糊 |
| `key` | 白底图设 `true`，只去掉和边缘连着的白色，不伤白衣服 |
| `top` `chin` `foot` | 头顶、下巴、脚底在图里的百分比，用 `ruler` 读。三个都写才会算“头占身高” |
| `note` | 写在名字下面的短评 |

`ruler` 和 body 模式都会先去掉四周空白，所以百分比可以直接搬过来。`ruler` 看白底图加 `--key`，看大图里的一块加 `--crop 左,上,宽,高`。

canvas 模式会打印每张图最低点和高度，同一行跳动超过画布高度 4% 会提醒。这只是提醒，姿势不同本来就会变。
