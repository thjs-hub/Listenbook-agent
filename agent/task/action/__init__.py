"""Action 接口与注册 —— 阶段 4.4 实现。

包含：
- base.py      BaseAction 抽象接口 + ActionCall + ActionResult
- register.py  ActionRegister 注册表
- runner.py    ActionRunner 执行器
- builder.py   build_action_runner 工厂函数
- builtin/     内置 Action（action_response, action_listen）
- customer/    听书平台业务 Action
"""
