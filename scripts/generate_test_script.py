#!/usr/bin/env python3
"""
测试脚本生成器
根据视频分析数据和模板生成 Excel 格式的测试脚本
"""

import os
import sys
import json
import argparse
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
from copy import copy

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    raise ImportError("请安装 openpyxl: pip install openpyxl")


# 默认模板结构定义
DEFAULT_TEMPLATE = {
    "header_row": 1,  # 标题行
    "info_row": 2,    # 信息行（案例编号、名称、测试人）
    "purpose_row": 3, # 目的行
    "scenario_start_row": 5,  # 场景开始行
    "step_header_row": 6,     # 步骤表头行
    "step_start_row": 7,      # 步骤开始行
    "columns": {
        "序号": "A",
        "步骤说明": "B",
        "测试数据": "G",
        "用户名": "I",
        "系统菜单路径": "L",
        "测试结果": "O"
    }
}


def create_test_script_from_template(
    output_path: str,
    template_path: Optional[str] = None,
    test_cases: List[Dict] = None,
    test_data: Dict = None
) -> str:
    """
    从模板创建测试脚本 Excel

    Args:
        output_path: 输出文件路径
        template_path: 模板文件路径
        test_cases: 测试案例列表
        test_data: 测试数据（地址、账号等）

    Returns:
        输出文件路径
    """
    if template_path and os.path.exists(template_path):
        wb = load_workbook(template_path)
        # 保留目录和测试数据sheet
        if "测试脚本" in wb.sheetnames:
            # 复制测试脚本sheet作为模板
            template_sheet = wb["测试脚本"]
    else:
        wb = Workbook()
        # 创建默认结构
        create_default_sheets(wb)

    # 添加测试案例
    if test_cases:
        for tc in test_cases:
            add_test_case_sheet(wb, tc, template_path)

    # 更新测试数据
    if test_data and "测试数据" in wb.sheetnames:
        update_test_data_sheet(wb["测试数据"], test_data)

    # 更新目录
    if "目录" in wb.sheetnames:
        update_catalog_sheet(wb["目录"], test_cases)

    # 删除空白的测试脚本sheet（如果存在）
    if "测试脚本" in wb.sheetnames and test_cases:
        del wb["测试脚本"]

    wb.save(output_path)
    print(f"测试脚本已生成: {output_path}")
    return output_path


def create_default_sheets(wb: Workbook):
    """创建默认的sheet结构"""
    # 目录sheet
    catalog_sheet = wb.active
    catalog_sheet.title = "目录"
    catalog_sheet.append(["测试案例编号", "目录", "对应系统", "业务场景", "备注"])

    # 测试数据sheet
    data_sheet = wb.create_sheet("测试数据")
    data_sheet.append(["测试地址"])
    data_sheet.append(["EC登录账号："])
    data_sheet.append(["ECP登入账号"])
    data_sheet.append([])
    data_sheet.append([])
    data_sheet.append([])
    data_sheet.append(["测试数据"])


def add_test_case_sheet(wb: Workbook, test_case: Dict, template_path: Optional[str] = None):
    """
    添加测试案例sheet

    Args:
        wb: Workbook对象
        test_case: 测试案例数据
        template_path: 模板路径
    """
    sheet_name = test_case.get("name", "测试案例")[:31]  # Excel sheet名最长31字符
    sheet = wb.create_sheet(sheet_name)

    # 设置列宽
    sheet.column_dimensions['A'].width = 6
    sheet.column_dimensions['B'].width = 60
    sheet.column_dimensions['G'].width = 20
    sheet.column_dimensions['I'].width = 15
    sheet.column_dimensions['L'].width = 40
    sheet.column_dimensions['O'].width = 15

    # 定义样式
    header_font = Font(bold=True, size=14)
    bold_font = Font(bold=True)
    center_alignment = Alignment(horizontal='center', vertical='center')
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # 第1行：标题
    sheet.merge_cells('A1:O1')
    sheet['A1'] = '测试案例单'
    sheet['A1'].font = header_font
    sheet['A1'].alignment = center_alignment

    # 第2行：案例编号、名称、测试人
    sheet['A2'] = '测试案例编号'
    sheet['A2'].font = bold_font
    sheet['C2'] = test_case.get("case_id", "")
    sheet['G2'] = '测试案例名称'
    sheet['G2'].font = bold_font
    sheet['H2'] = test_case.get("name", "")
    sheet['J2'] = '测试人'
    sheet['J2'].font = bold_font

    # 第3行：测试内容和目的
    sheet['A3'] = '测试内容和目的'
    sheet['A3'].font = bold_font
    sheet.merge_cells('C3:O3')
    sheet['C3'] = test_case.get("purpose", "")

    # 添加场景
    current_row = 5
    scenarios = test_case.get("scenarios", [])

    for scenario in scenarios:
        # 场景标题
        scenario_title = scenario.get("title", f"场景{scenarios.index(scenario) + 1}")
        sheet.merge_cells(f'A{current_row}:O{current_row}')
        sheet[f'A{current_row}'] = scenario_title
        sheet[f'A{current_row}'].font = bold_font
        current_row += 1

        # 步骤表头
        headers = ['序号', '步骤说明', '测试数据', '用户名', '系统菜单路径', '测试结果']
        cols = ['A', 'B', 'G', 'I', 'L', 'O']
        for col, header in zip(cols, headers):
            sheet[f'{col}{current_row}'] = header
            sheet[f'{col}{current_row}'].font = bold_font
            sheet[f'{col}{current_row}'].alignment = center_alignment
            sheet[f'{col}{current_row}'].border = thin_border
        current_row += 1

        # 步骤内容
        steps = scenario.get("steps", [])
        for i, step in enumerate(steps, 1):
            sheet[f'A{current_row}'] = i
            sheet[f'A{current_row}'].alignment = center_alignment

            sheet[f'B{current_row}'] = step.get("description", "")
            sheet[f'G{current_row}'] = step.get("test_data", "")
            sheet[f'I{current_row}'] = step.get("username", "")
            sheet[f'L{current_row}'] = step.get("menu_path", "")
            sheet[f'O{current_row}'] = step.get("result", "")

            # 添加边框
            for col in cols:
                sheet[f'{col}{current_row}'].border = thin_border

            current_row += 1

        # 场景之间空一行
        current_row += 1


def update_test_data_sheet(sheet, test_data: Dict):
    """更新测试数据sheet"""
    if test_data.get("test_url"):
        sheet['B1'] = test_data["test_url"]

    if test_data.get("ec_account"):
        sheet['B2'] = test_data["ec_account"]

    if test_data.get("ecp_account"):
        sheet['B3'] = test_data["ecp_account"]


def update_catalog_sheet(sheet, test_cases: List[Dict]):
    """更新目录sheet"""
    row = 2
    for tc in test_cases:
        sheet[f'A{row}'] = tc.get("case_id", "")
        sheet[f'B{row}'] = tc.get("name", "")
        sheet[f'C{row}'] = tc.get("system", "")
        sheet[f'D{row}'] = tc.get("scenario", "")
        sheet[f'E{row}'] = tc.get("remark", "")
        row += 1


def generate_test_script_from_video_data(
    video_data: Dict,
    output_path: str,
    template_path: Optional[str] = None,
    case_id: Optional[str] = None,
    case_name: Optional[str] = None,
    tester: Optional[str] = None
) -> str:
    """
    从视频分析数���生成测试脚本

    Args:
        video_data: 视频分析数据（包含关键帧、转写文字等）
        output_path: 输出文件路径
        template_path: 模板文件路径
        case_id: 测试案例编号
        case_name: 测试案例名称
        tester: 测试人

    Returns:
        输出文件路径
    """
    # 解析视频数据，提取测试步骤
    test_case = parse_video_data_to_test_case(
        video_data,
        case_id=case_id,
        case_name=case_name,
        tester=tester
    )

    # 生成测试脚本
    return create_test_script_from_template(
        output_path=output_path,
        template_path=template_path,
        test_cases=[test_case]
    )


def parse_video_data_to_test_case(
    video_data: Dict,
    case_id: Optional[str] = None,
    case_name: Optional[str] = None,
    tester: Optional[str] = None
) -> Dict:
    """
    解析视频数据，转换为测试案例格式

    Args:
        video_data: 视频分析数据
        case_id: 测试案例编号
        case_name: 测试案例名称
        tester: 测试人

    Returns:
        测试案例字典
    """
    # 提取关键帧和转写文字
    keyframes = video_data.get("keyframes", [])
    transcription = video_data.get("transcription", {})
    segments = transcription.get("segments", [])

    # 根据关键帧和转写文字划分场景和步骤
    scenarios = []
    current_scenario = {
        "title": "场景一：基本操作",
        "steps": []
    }

    for i, kf in enumerate(keyframes):
        timestamp = kf.get("timestamp", 0)

        # 查找对应时间段的转写文字
        related_segments = [
            seg for seg in segments
            if abs(seg.get("start", 0) - timestamp) < 5
        ]

        description = " ".join(seg.get("text", "") for seg in related_segments)
        if not description:
            description = f"操作步骤 {i + 1}"

        step = {
            "description": description,
            "test_data": "",
            "username": "",
            "menu_path": extract_menu_path(description),
            "result": ""
        }

        current_scenario["steps"].append(step)

    if current_scenario["steps"]:
        scenarios.append(current_scenario)

    # 构建测试案例
    test_case = {
        "case_id": case_id or generate_case_id(),
        "name": case_name or video_data.get("title", "测试案例"),
        "purpose": video_data.get("description", ""),
        "tester": tester or "",
        "system": video_data.get("system", "SAP SuccessFactors"),
        "scenario": video_data.get("scenario", ""),
        "remark": "",
        "scenarios": scenarios
    }

    return test_case


def extract_menu_path(text: str) -> str:
    """
    从文字中提取系统菜单路径

    Args:
        text: 步骤描述文字

    Returns:
        系统菜单路径
    """
    # 常见的SF菜单关键词
    menu_keywords = [
        "员工中心", "员工团队管理员", "系统管理员", "人事管理员",
        "绩效管理", "招聘管理", "学习管理", "薪酬管理",
        "组织管理", "岗位管理", "人事流程", "报表管理"
    ]

    for keyword in menu_keywords:
        if keyword in text:
            # 尝试提取菜单路径
            return extract_path_after_keyword(text, keyword)

    return ""


def extract_path_after_keyword(text: str, keyword: str) -> str:
    """提取关键词后的菜单路径"""
    idx = text.find(keyword)
    if idx == -1:
        return ""

    # 提取关键词开始的部分
    remaining = text[idx:]

    # 清理并格式化为菜单路径
    parts = []
    for separator in ["-", ">", "→", "/", "：", ":"]:
        if separator in remaining:
            parts = [p.strip() for p in remaining.split(separator) if p.strip()]
            break

    if parts:
        return "-".join(parts[:3])  # 最多保留3级菜单

    return keyword


def generate_case_id() -> str:
    """生成测试案例编号"""
    date_str = datetime.now().strftime("%Y%m%d")
    return f"TC_{date_str}_001"


def main():
    parser = argparse.ArgumentParser(description="生成测试脚本Excel")
    parser.add_argument("input", help="输入JSON文件（包含视频分析数据）")
    parser.add_argument("-o", "--output", help="输出Excel文件路径")
    parser.add_argument("-t", "--template", help="模板Excel文件路径")
    parser.add_argument("--case-id", help="测试案例编号")
    parser.add_argument("--case-name", help="测试案例名称")
    parser.add_argument("--tester", help="测试人")

    args = parser.parse_args()

    # 确定输出路径
    if args.output:
        output_path = args.output
    else:
        base = os.path.splitext(args.input)[0]
        output_path = f"{base}_测试脚本.xlsx"

    # 读取输入数据
    with open(args.input, "r", encoding="utf-8") as f:
        video_data = json.load(f)

    # 生成测试脚本
    generate_test_script_from_video_data(
        video_data=video_data,
        output_path=output_path,
        template_path=args.template,
        case_id=args.case_id,
        case_name=args.case_name,
        tester=args.tester
    )


if __name__ == "__main__":
    main()
