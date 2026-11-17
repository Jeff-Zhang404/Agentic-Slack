# CS 269-3 · C 的任务清单

起始代码与测试（Starter & Tests）

## 第一次对接

- [ ] 和 A 确认两个必做 API 的字段、状态码、边界情况和错误优先级，按冻结的 Spec 写测试。
- [ ] 准备 `requirements.txt`、`starter_app/main.py` 和 `starter_app/db.py`。确认 `GET /health` 返回 `200`，必做业务路由对有效请求返回占位状态 `501`。
- [ ] 建好 `channels(id,name)` 和 `messages(id,channel_id,content)` 起始表。数据库路径可配置，测试使用临时数据库。
- [ ] 编写 `checks/dev/test_channels.py` 与 `checks/dev/test_messages.py`。覆盖成功 `201`、空输入 `400`、重复频道名 `409` 和频道不存在 `404`。为发送消息独立准备已有频道。
- [ ] 对 Starter 确认健康检查通过，业务的正常请求测试执行到断言并因 `501` 失败。把 Starter、开发测试、启动与测试命令、工作目录和数据库配置交给 B。

## 独立评分与展示

- [ ] 编写 `evaluation/test_*.py`，用不同输入和独立夹具检查约定边界。消息历史纳入范围时，补开发与评分场景覆盖顺序、频道隔离和 `404`。
- [ ] 两种模式结束后，用同一版独立测试分别评分，确认测试导入对应 `run_id` 的生成代码。
- [ ] 把 `run_id`、`passed/total`、分任务结果和运行状态交给 A，标明启动或环境错误。准备 API Demo，并说明开发测试与独立评分的用途。
