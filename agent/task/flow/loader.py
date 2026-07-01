"""FlowLoader —— 阶段 4.1 实现。

从 YAML 文件加载 Flow 定义，构建 FlowsList。
"""

from __future__ import annotations

from pathlib import Path

import yaml

from agent.task.flow.flows import Flow, FlowsList, FlowSlot
from agent.task.flow.links import FlowStepConditionLink, FlowStepFallbackLink, FlowStepStaticLink
from agent.task.flow.steps import (
    ActionFlowStep,
    CollectFlowStep,
    EndFlowStep,
    FlowStep,
    StartFlowStep,
)


class FlowLoader:
    """从 YAML 文件加载 Flow 定义。"""

    def load_many_yaml(self, file_paths: list[Path]) -> FlowsList:
        """加载多个 YAML 文件，合并为 FlowsList。"""
        all_flows: list[Flow] = []
        for path in file_paths:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            all_flows.extend(self._parse_flows(data))
        return FlowsList(flows=all_flows)

    def _parse_flows(self, data: dict) -> list[Flow]:
        if not data or "flows" not in data:
            return []

        slots_raw = data.get("slots", {})
        flows: list[Flow] = []

        for flow_id, flow_data in data["flows"].items():
            # 解析步骤
            steps: list[FlowStep] = []
            for step_data in flow_data.get("steps", []):
                step = self._parse_step(step_data)
                steps.append(step)

            # 只收集该流程实际使用的槽位
            used_slot_names: set[str] = set()
            for step in steps:
                if hasattr(step, "slot_name") and step.slot_name:
                    used_slot_names.add(step.slot_name)
                if hasattr(step, "args") and isinstance(step.args, dict):
                    self._collect_slot_refs(str(step.args), used_slot_names)

            # 解析槽位 —— 仅保留该流程引用的槽位
            slot_defs: dict[str, FlowSlot] = {}
            for slot_name, slot_info in slots_raw.items():
                if slot_name in used_slot_names:
                    slot_defs[slot_name] = FlowSlot(
                        name=slot_name,
                        type=slot_info.get("type", "text"),
                        label=slot_info.get("label", ""),
                        description=slot_info.get("description", ""),
                    )

            flows.append(Flow(
                flow_id=flow_id,
                flow_name=flow_data.get("name", flow_id),
                description=flow_data.get("description", ""),
                steps=steps,
                slots=slot_defs,
            ))

        return flows

    def _parse_step(self, data: dict) -> FlowStep:
        step_type = data.get("type", "start")
        step_id = data.get("id", "")
        next_links = self._parse_links(data.get("next", []))

        if step_type == "start":
            return StartFlowStep(id=step_id, next=next_links)
        elif step_type == "end":
            return EndFlowStep(id=step_id, next=next_links)
        elif step_type == "collect":
            return CollectFlowStep(
                id=step_id,
                next=next_links,
                slot_name=data.get("slot_name", ""),
                response=data.get("response", {}),
                validate=data.get("validate"),
            )
        elif step_type == "action":
            return ActionFlowStep(
                id=step_id,
                next=next_links,
                action=data.get("action", ""),
                args=data.get("args", {}),
            )
        else:
            raise ValueError(f"Unknown step type: {step_type}")

    def _parse_links(self, raw_links: list) -> list[FlowLink]:
        if not raw_links:
            return []

        links: list[FlowLink] = []
        for item in raw_links:
            if "if" in item:
                links.append(FlowStepConditionLink(
                    target=item.get("then", item.get("else", "")),
                    condition=item["if"],
                ))
            elif "elif" in item:
                links.append(FlowStepConditionLink(
                    target=item.get("then", ""),
                    condition=item["elif"],
                ))
            elif "else" in item:
                links.append(FlowStepFallbackLink(target=item["else"]))
            else:
                links.append(FlowStepStaticLink(target=item.get("target", item)))
        return links

    @staticmethod
    def _collect_slot_refs(text: str, slot_names: set[str]) -> None:
        """从 Jinja2 模板文本中提取 slots.xxx 引用。"""
        import re
        for match in re.finditer(r"slots\.(\w+)", text):
            slot_names.add(match.group(1))
