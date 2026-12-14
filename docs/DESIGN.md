# gitscrub · 设计说明

## 定位
验证凭据是否真从 Git 历史抹除——解析 git log --all -p，只扫新增行，避免把「删掉的那行」误判为现存。

## 核心机制
commit abc1234def56 新增行含 AKIA…，commit 9999999 只删不掉 → verdict=HISTORY_DIRTY，默认门禁退出 1

## 数据流
输入 → 解析/归一 → 规则匹配/状态机 → Report（单一数据源） → text/json 两种渲染。

## 约定
- 两格式同结论：渲染层只读同一个 Report，不各自判断。
- 静默可见：无 finding 时写 note 说明检测边界。
- 零第三方依赖：全部用 Python 标准库实现解析器。

## 后续
直连 git plumbing 流式扫描；支持 bare repo；凭据自动轮换工单联动
