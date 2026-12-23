# 京东卫浴投放复盘与小时级建议

当前版本供投手离线复核。示例均使用合成数据，不连接京东账户，不执行调价。

## 如何验收

使用 Python 3.10 或更高版本，在仓库根目录运行以下命令。

```sh
python -B -m unittest discover -s jd_pilot -v
cd jd_pilot
python -B engine.py
python -B learn.py
```

首轮本地验证通过 12 项测试。用相同的基准样本只改变数据延迟，20 分钟时输出 UP，21 分钟时输出 HOLD。20 分钟是实验参数，需由投手结合后台更新时效确认。测试通过只能说明程序按预期执行，无法证明实际投放收益。

- [运行方式和规则说明](jd_pilot/README.md)
- [测试用例](jd_pilot/test_engine.py)
- [模拟输入](jd_pilot/example.json) 与 [回放结果](jd_pilot/results.json)
- [投手访谈与数据核对清单](CHECKLIST.md)

仓库中不提交真实经营数据、账户凭证及客户信息。
