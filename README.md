# iptv-verified

每天自动从 [Free-TV/IPTV](https://github.com/Free-TV/IPTV) 上游播放列表筛选出 HLS manifest 实际可访问的频道(主清单 + 首个子清单均返回 `#EXTM3U`),生成 `playlist.m3u`。

订阅地址(导入任意 IPTV 播放器):

```
https://raw.githubusercontent.com/laik/iptv-verified/main/playlist.m3u
```

由 GitHub Actions 每日更新(`.github/workflows/update.yml`),也可在 Actions 页手动触发。
验证在 GitHub 服务器上进行,你本地网络能播哪些还受地区限制影响。
