# 京东卫浴投放复盘与小时级建议

## 第二天的工作

- [三张表能支持哪些分析、三款工具对比和两组费率模拟](day-02.md)
- [14 天日报检查脚本](jd_pilot/day02.py)与[新增测试](jd_pilot/test_day02.py)

## 第一天的工作

- [投手可以直接照着准备的资料清单](day-01.md)
- [三张表的核对记录和两次决策的复盘模板](review-template.md)
- [访谈时要追问的问题](CHECKLIST.md)

先用一家店、一款核心商品、一条手动计划，核对最近连续 14 天的历史记录。店铺、商品和计划待投手确认，以下程序只演示模拟数据的处理方式。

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
