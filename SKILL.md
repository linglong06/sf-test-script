---
name: sf-test-script
description: SAP SuccessFactors 测试脚本生成器。从系统操作录屏视频自动生成标准化的测试案例脚本Excel。解析录屏内容、提取操作步骤、识别系统菜单路径，参照模板生成专业的测试脚本文档。触发场景：(1) 用户提供SF操作录屏视频需要生成测试脚本 (2) 用户提到"测试脚本"、"测试案例"、"测试用例"、"UAT脚本" (3) 用户需要从视频生成测试文档 (4) 用户需要批量生成测试案例。
---

# SAP SuccessFactors 测试脚本生成器

从 SAP SuccessFactors 操作录屏视频自动生成标准化的测试案例脚本 Excel 文档。

## 工作流程

```
视频输入 → 关键帧提取 → 语音转文字 → 步骤识别 → 菜单路径提取 → 测试脚本生成
```

### Step 1: 接收视频并确认需求

1. 接收用户提供的视频文件（支持 MP4、MOV、AVI 等格式）
2. 询问用户以下信息：
   - **测试案例名称**: 测试脚本的主题名称
   - **测试案例编号**: 如 Sunda_HR_01（可选，自动生成）
   - **测试人**: 执行测试的人员名称（可选）
   - **SF 模块**: 涉及哪个 SuccessFactors 模块
   - **模板文件**: 是否使用自定义模板（默认使用标准模板）

### Step 2: 提取关键帧

使用 `scripts/extract_frames.py` 从视频中提取关键帧：

```bash
python scripts/extract_frames.py <video_path> -o <output_dir> -m auto -n 50
```

**提取模式**:
- `auto`: 自动选择最佳模式（推荐）
- `scene`: 检测场景变化提取
- `motion`: 检测鼠标运动/操作节点
- `interval`: 按固定时间间隔提取

### Step 3: 语音转文字

使用 `scripts/transcribe.py` 提取视频中的语音旁白：

```bash
python scripts/transcribe.py <audio_path> -p whisper -l zh --json output.json
```

**支持的服务商**:
- `whisper` (默认): 本地 OpenAI Whisper 模型，无需 API Key
- `funasr`: 阿里开源 FunASR 模型，支持时间戳
- `baidu`: 百度语音识别 API（需配置 API Key）
- `aliyun`: 阿里云语音识别 API（需配置 API Key）
- `tencent`: 腾讯云语音识别 API（需配置 API Key）

### Step 4: 分析视频内容

Claude 会分析提取的关键帧和转写文字：
- 识别操作场景和步骤划分
- 提取每个步骤的操作说明
- 识别系统菜单路径
- 提取测试数据（输入值、账号等）

### Step 5: 生成测试脚本

使用 `scripts/generate_test_script.py` 生成 Excel 测试脚本：

```bash
python scripts/generate_test_script.py <video_data.json> -o <output.xlsx> -t <template.xlsx>
```

## 测试脚本模板结构

生成的 Excel 测试脚本包含以下 Sheet：

### 1. 目录 Sheet
| 测试案例编号 | 目录 | 对应系统 | 业务场景 | 备注 |
|-------------|------|---------|---------|------|

### 2. 测试数据 Sheet
- 测试地址
- EC登录账号
- ECP登入账号
- 测试数据列表

### 3. 测试脚本 Sheet（每个测试案例一个Sheet）

**标准结构**：
```
测试案例单
测试案例编号 | 测试案例名称 | 测试人
测试内容和目的
场景一：XXX
序号 | 步骤说明 | 测试数据 | 用户名 | 系统菜单路径 | 测试结果
  1  | ...      | ...      | ...    | ...          | ...
  2  | ...      | ...      | ...    | ...          | ...
```

**多场景支持**：
- 一个测试案例可包含多个场景
- 每个场景独立的步骤表格
- 自动识别场景切换

## 步骤识别规则

系统会根据以下特征识别操作步骤：

1. **画面变化**: 检测界面跳转、弹窗、页面切换
2. **语音提示**: 分析旁白中的操作说明
3. **鼠标操作**: 检测点击、输入、拖拽等操作
4. **关键元素**: 识别按钮点击、表单填写、数据提交

## 系统菜单路径提取

从视频中提取 SF 系统菜单路径，格式示例：
- 员工团队管理员-员工管理报表管理-员工花名册
- 系统管理员-基础数据管理-组织架构
- 人事管理员-人事流程-入职管理

## 依赖安装

```bash
# 核心依赖
pip install opencv-python pillow openpyxl

# 语音识别（Whisper 本地模型，推荐）
pip install openai-whisper

# 视频处理
pip install ffmpeg-python

# 可选：FunASR（阿里开源，支持时间戳）
pip install funasr modelscope

# 可选：云服务商 API
pip install baidu-aip           # 百度
pip install tencentcloud-sdk-python  # 腾讯云
```

## 使用示例

**示例 1: 基本使用**

```
用户: 这是一个员工入职操作的录屏视频，请生成测试脚本。
助手: 收到！我来处理这个视频并生成测试脚本。
      [提取关键帧] → [语音转文字] → [识别步骤] → [生成Excel]
      已生成：员工入职测试脚本.xlsx
```

**示例 2: 指定模板**

```
用户: 请用 /path/to/template.xlsx 模板为这个绩效评估视频生成测试脚本。
助手: 好的，我将使用指定模板生成测试脚本。
      [处理视频] → [匹配模板格式] → [生成Excel]
      已生成：绩效评估测试脚本.xlsx
```

**示例 3: 批量处理**

```
用户: 这里有5个SF操作视频，请批量生成测试脚本。
助手: 我将依次处理每个视频并生成测试脚本。
      [处理视频1] → [处理视频2] → ...
      已生成：测试脚本汇总.xlsx（包含5个测试案例）
```

## 输出规范

- **文件格式**: Microsoft Excel (.xlsx)
- **命名规范**: {测试案例名称}_测试脚本_{日期}.xlsx
- **编码**: UTF-8
- **格式**: 遵循模板样式，保持一致的颜色和字体

## SF 模块参考

参考 `references/sf_modules.md` 获取 SAP SuccessFactors 各模块的术语和操作说明。

**核心模块**:
- Employee Central (EC): 员工中心
- Performance & Goals (PMGM): 绩效与目标
- Learning: 学习管理
- Recruiting: 招聘管理
- Compensation: 薪酬管理
- Succession & Development: 继任与发展

&nbsp;
