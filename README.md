# iptv-verified

每天自动从 [Free-TV/IPTV](https://github.com/Free-TV/IPTV) 上游播放列表筛选出真实可播的频道:主清单 → 最高码率子清单 → 首个媒体分片(下载前 64KB)三步全部成功才保留,生成 `playlist.m3u`。

**优质频道排前**:按 分辨率 ↓ → 码率 ↓ → 响应速度 ↑ 排序。

订阅地址(导入任意 IPTV 播放器):

```
https://raw.githubusercontent.com/laik/iptv-verified/main/playlist.m3u
```

由 GitHub Actions 每日更新(`.github/workflows/update.yml`),也可在 Actions 页手动触发。
验证在 GitHub 服务器上进行,你本地网络能播哪些还受地区限制影响。
