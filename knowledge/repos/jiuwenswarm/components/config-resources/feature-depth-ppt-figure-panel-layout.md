---
title: "PPT 图表面板布局引擎（figure-panel.js）：实现深读（历史基线 f0a69728）"
created: 2026-10-06
updated: 2026-12-27
type: architecture
tags: [jiuwenswarm]
sources: [openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L1-L7, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L17-L21, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L34-L35, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L82-L101, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L42-L75, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L82-L88, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L26-L37, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L83-L87, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L8-L8, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L26-L36, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L10-L21, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L104-L104]
feature: "ppt-figure-panel-layout"
entry_points: ["jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/ppt-creation/scripts/figure-panel.js"]
source_globs: ["jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/ppt-creation/scripts/figure-panel.js"]
---

# PPT 图表面板布局引擎（figure-panel.js）：实现深读

> `5d112867` 的核对入口为 [figure-panel.js](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/ppt-creation/scripts/figure-panel.js)。下文保留 `f0a69728` 的历史证据，不能直接作为当前实现的依据。

[功能概览](feature-ppt-figure-panel-layout.md) · [owner 入口](_index.md)

<!-- kb:depth feature=ppt-figure-panel-layout facet=flow pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b sha256=289e68c283e5e64597c9bbdc70841b4911b926219e922682844ed44b36b3b5e2 -->
**renderFigurePanel：读尺寸→layoutFigures 分行缩放→逐图贴图并按需加标签**
renderFigurePanel 对每个 figure 调 pngSize 得宽高比，layoutFigures 在 bounds.w×h 内分行并整体缩放，随后内容不足时垂直居中（oy），逐 rect 调 slide.addImage，仅当 f.label 存在才 slide.addText 居中中文标签，返回 layoutFigures 的结果。

来源：[jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L82–L101](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js#L82-L101)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":101,"path":"jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js","sha256":"eba4a1fac821e8ffe0ec288014f882e94195c44ea50fbf9786a7fa6e83c27c34","start":82}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=ppt-figure-panel-layout facet=api pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b sha256=8b93f90526b655c674c4057da0ee028203add23bc3450d8c791e266ea2d1a2e9 -->
**layoutFigures(figs, w, h) 纯几何返回 {rects, rows, scale, totalH}；renderFigurePanel({slide, figures, bounds})**
figs 需带 ar 字段；返回 rects（含 i,x,y,w,h,labelY，相对区域左上角）、行数 rows、scale=min(1, 可用高/自然高和)、累计 totalH。renderFigurePanel 只接 slide（无 pres 参数），figures 元素需 path 与可选 label，bounds 需 x,y,w,h，返回布局结果。

来源：[jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L42–L75](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js#L42-L75), [jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L82–L88](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js#L82-L88)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":75,"path":"jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js","sha256":"edab8f9189ffe0cb23724cf3580c9df477cbd22d1f8c28cc27f829c3dd4f3335","start":42},{"end":88,"path":"jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js","sha256":"5ee3bee8eef705a3171f6db96f32dc279a6a82806fa9c9bca6c1b634d734a177","start":82}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=ppt-figure-panel-layout facet=failure_modes pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b sha256=747ea29a541477fdd4bf94e5b03a8e9849c4ba50a0801a292db0e1c07a5b5fd4 -->
**非 PNG 或缺 IHDR 时同步 throw；文件描述符由 finally 保证关闭**
pngSize 先 openSync 再 try/finally closeSync；签名不是 0x89504e47 抛 `not a PNG: <path>`，offset 12–16 非 "IHDR" 抛 `not a PNG: missing IHDR: <path>`。异常沿 renderFigurePanel 同步上抛，无捕获分支。仅校验 24 字节头部，不证明完整 PNG 有效性。

来源：[jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L26–L37](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js#L26-L37), [jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L83–L87](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js#L83-L87)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":37,"path":"jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js","sha256":"82989608c7114b85b74bdbb387acfa94e85ce304decfcf5b288f6d4e239e2e0c","start":26},{"end":87,"path":"jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js","sha256":"7636ac016aaa3165473453306ce48d571f85e6fde6d97f4a336d65193b977248","start":83}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=ppt-figure-panel-layout facet=tradeoffs pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b sha256=e60936995a6a252b03076b14fd387125622f75df23749586b5f1ee04645250d0 -->
**全同步几何引擎换取可顺序调用；常量复制带来漂移风险（推断）**
设计推断（非作者历史意图）：

收益：全部同步使 slides.js 能按顺序调用组件、无需异步图片解码（注释明确此意图）。成本（推断）：LABEL_FONT/LABEL_COLOR 复制自 components.js 而非共享来源，两处可能不同步漂移；且 pngSize 只认 IHDR 在固定偏移的 PNG，其他图片格式直接抛错。

来源：[jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L1–L7](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js#L1-L7), [jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L17–L21](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js#L17-L21), [jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L34–L35](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js#L34-L35)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":7,"path":"jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js","sha256":"7cba52ab467df06baec56a26becac01fcd37901612ecbc2fa80538b38ffb01bf","start":1},{"end":21,"path":"jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js","sha256":"f07809fa1b601f5778759d3f3f389bd46c7ea07d0a3c5166eec023bda222a88e","start":17},{"end":35,"path":"jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js","sha256":"026b1e5be1d24f21ad95370568ffb69e986b44d970f1adaeb6fd0a5df8306325","start":34}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=ppt-figure-panel-layout facet=configuration pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b sha256=d92c4e0f6ac4daa8cb5ab2078f8ed5ad5e26d0239b2ac18a91ef7b8d2f8e3add -->
**模块内固定布局常量 WIDE_AR/LABEL_H/GAP 及镜像的标签样式**
布局由三个模块内常量控制：WIDE_AR = 2.5（宽高比达到该值的图独占一行，注释要求介于 1.48 与 2.96 之间）、LABEL_H = 0.22 英寸（每行下方中文标签保留高度）、GAP = 0.12 英寸（行间与并排图间距）。标签字体 Microsoft YaHei 与颜色 595757 从 components.js 镜像复制以避免循环依赖。这些常量随 module.exports 一并导出。

来源：[jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L10–L21](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js#L10-L21), [jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L104–L104](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js#L104-L104)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":21,"path":"jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js","sha256":"bd17ba66392537858ecbe625481e79b9a7beb3edf52da449408f6e0551afd2bb","start":10},{"end":104,"path":"jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js","sha256":"2deb16dfacd84faad3f619e2c27e0c20e8350a5d89b099396cd72908c5c7b2d8","start":104}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=ppt-figure-panel-layout facet=dependencies pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b sha256=b36357b39aefe33b0d3276235e4276b9f74a726374ee3f99dd3244359b01c0ec -->
**依赖 Node fs 同步读取 PNG 头；标签样式常量从 components.js 镜像复制**
pngSize 用 fs.openSync/readSync/closeSync 同步读取文件前 24 字节，从 IHDR 解析宽高；LABEL_FONT/LABEL_COLOR 因 components.js 反向 require 本模块而复制而非导入。

来源：[jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L8–L8](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js#L8-L8), [jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L17–L21](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js#L17-L21), [jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js:L26–L36](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js#L26-L36)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":8,"path":"jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js","sha256":"ce3822849188a67f488305db5ed8b28b142e623f8071511f9929e86363c3ad0f","start":8},{"end":21,"path":"jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js","sha256":"f07809fa1b601f5778759d3f3f389bd46c7ea07d0a3c5166eec023bda222a88e","start":17},{"end":36,"path":"jiuwenswarm/resources/agent/workspace/skills/ppt-creation/scripts/figure-panel.js","sha256":"6b8dd60868ece347208d87dcb681ea74ade35132b91ac3b72f6a33ea57c7555b","start":26}],"trace":[]} -->
<!-- /kb:depth -->
