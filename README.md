# Himawari Fire Demo

[![Status](https://img.shields.io/badge/status-MVP-orange)](https://github.com/P-Coke/himawari-fire-demo)
[![Input](https://img.shields.io/badge/input-Himawari%20NetCDF-blue)](https://github.com/P-Coke/himawari-fire-demo)
[![Mode](https://img.shields.io/badge/runtime-local%20service-green)](https://github.com/P-Coke/himawari-fire-demo)

中文 | [English](#english)

基于 Himawari-8/9 NetCDF 数据的火点识别最小可行项目（MVP）。

当前仓库聚焦一条可运行主线：本地 NetCDF 文件输入、ROI 裁剪、去云处理、滚动历史背景、火点判别与结果输出。项目暂不引入复杂分布式架构，也未将 HSD 处理纳入正式主链。

## 项目简介

- 输入：本地 Himawari NetCDF 文件目录
- 处理：ROI 裁剪、去云、滚动历史背景、火点检测
- 输出：按输入文件分目录生成 `fire_list.csv`、`summary.json`、`debug_arrays.npz`
- 运行形态：单次运行或 `--loop` 轮询目录

## 当前状态

- 已实现 NetCDF 主线本地单体服务
- 已支持已处理文件跳过、失败记录、结构化日志、历史快照自动清理
- HSD 暂不作为正式输入路径；若后续启用，需提供同一时刻同一波段完整 10 段文件
- 下载器 `himawari-downloader` 当前仅作为后续接入能力保留，未接入服务主流程

## 目录说明

- [demo](D:\Project\Fire-Detect\demo)：当前可运行的服务化 demo
- [简化版说明.md](D:\Project\Fire-Detect\简化版说明.md)：当前 MVP 设计依据
- `external/`：建议本地按需克隆 `himawari-downloader` 与 `himawari_hsd2nc`，不作为本仓库首版提交内容

## 目录结构

```text
himawari-fire-demo/
├─ demo/
│  ├─ main.py
│  ├─ demo_config.yaml
│  ├─ fire_demo/
│  ├─ tests/
│  ├─ history/
│  ├─ output_service/
│  └─ failed/
├─ 简化版说明.md
└─ README.md
```

## 快速开始

环境：

```powershell
conda activate fire-detect-demo
```

单次运行：

```powershell
python demo\main.py `
  --input-dir . `
  --output-dir demo\output_service `
  --failed-dir demo\failed `
  --config demo\demo_config.yaml
```

持续轮询：

```powershell
python demo\main.py `
  --input-dir . `
  --output-dir demo\output_service `
  --failed-dir demo\failed `
  --config demo\demo_config.yaml `
  --loop `
  --poll-seconds 30
```

## 当前输入契约

主输入为 Himawari NetCDF 文件，至少需要包含以下字段：

- `albedo_03`
- `albedo_04`
- `tbb_07`
- `tbb_14`
- `tbb_15`
- `SOZ`
- `latitude`
- `longitude`

## 路线说明

本仓库当前目标不是“一步到位的大系统”，而是先把火点识别主链做成一个可持续迭代、可重复运行、可验证结果的最小项目。后续再逐步补充：

- 下载接入
- 更物理化的背景函数
- HSD 转换与多输入链路
- 数据库/API/前端集成

---

## English

[![Status](https://img.shields.io/badge/status-MVP-orange)](https://github.com/P-Coke/himawari-fire-demo)
[![Input](https://img.shields.io/badge/input-Himawari%20NetCDF-blue)](https://github.com/P-Coke/himawari-fire-demo)
[![Mode](https://img.shields.io/badge/runtime-local%20service-green)](https://github.com/P-Coke/himawari-fire-demo)

Minimal viable fire-detection project for Himawari-8/9 NetCDF data.

This repository focuses on one runnable path: local NetCDF input, ROI cropping, cloud masking, rolling-history background estimation, fire detection, and structured output files. It intentionally avoids over-engineering at the current stage, and HSD is not part of the formal processing pipeline yet.

## Overview

- Input: local directory of Himawari NetCDF files
- Processing: ROI crop, cloud masking, rolling-history background, fire detection
- Output: per-input `fire_list.csv`, `summary.json`, and `debug_arrays.npz`
- Runtime: one-shot mode or directory polling with `--loop`

## Current Status

- NetCDF-based local monolithic service is implemented
- Processed-file skipping, failure recording, structured logs, and rolling-history cleanup are in place
- HSD is not yet a formal input path; when enabled later, it will require the full 10 segments for the target band and timestamp
- `himawari-downloader` is kept as a future integration capability and is not part of the current service flow
- `external/` is intentionally not part of the initial repository commit; clone `himawari-downloader` and `himawari_hsd2nc` locally only when needed

## Repository Layout

```text
himawari-fire-demo/
├─ demo/
│  ├─ main.py
│  ├─ demo_config.yaml
│  ├─ fire_demo/
│  ├─ tests/
│  ├─ history/
│  ├─ output_service/
│  └─ failed/
├─ 简化版说明.md
└─ README.md
```

## Quick Start

Environment:

```powershell
conda activate fire-detect-demo
```

Run once:

```powershell
python demo\main.py `
  --input-dir . `
  --output-dir demo\output_service `
  --failed-dir demo\failed `
  --config demo\demo_config.yaml
```

Run as a polling service:

```powershell
python demo\main.py `
  --input-dir . `
  --output-dir demo\output_service `
  --failed-dir demo\failed `
  --config demo\demo_config.yaml `
  --loop `
  --poll-seconds 30
```

## NetCDF Input Contract

Each input NetCDF file is expected to contain at least:

- `albedo_03`
- `albedo_04`
- `tbb_07`
- `tbb_14`
- `tbb_15`
- `SOZ`
- `latitude`
- `longitude`

## Roadmap

The near-term goal is not a large end-to-end system. The goal is to keep the fire-detection core runnable, testable, and easy to iterate on. Planned next steps include:

- downloader integration
- more physically grounded background functions
- HSD conversion and multi-input support
- database, API, and frontend integration
