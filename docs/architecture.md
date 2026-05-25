# 花卉温室出入库系统 - 架构设计文档

| 属性 | 内容 |
|------|------|
| 文档版本 | v2.3 |
| 更新日期 | 2026-05-24 |
| 变更记录 | v2.1→v2.2：温室汇总字段、批次号自动生成、经办人数据源改为用户管理、库存流水品种筛选、区域创建自动生成库位、用户simple-list接口；v2.2→v2.3：新增可配置多级审批链（审批链模板+实例快照+步骤日志） |

---

## 1. 技术选型

| 层次 | 技术 | 版本 | 说明 |
|------|------|------|------|
| 前端框架 | Vue 3 + TypeScript | 3.4+ | 组合式 API，类型安全 |
| 构建工具 | Vite | 5.x | 快速开发与构建 |
| UI 组件库 | Element Plus | 2.x | 成熟的 Vue3 组件库 |
| 状态管理 | Pinia | 2.x | Vue3 官方推荐 |
| 路由 | Vue Router | 4.x | 前端路由 |
| HTTP 客户端 | Axios | 1.x | 请求封装与拦截 |
| 图表 | ECharts | 5.x | 看板与报表可视化 |
| 日期处理 | dayjs | 1.x | 轻量级日期库 |
| 后端框架 | FastAPI | 0.110+ | 高性能异步 Python 框架 |
| ORM | SQLAlchemy | 2.0+ | 声明式映射 |
| 数据库迁移 | Alembic | 1.x | 版本化数据库变更 |
| 认证 | python-jose | 3.x | JWT Token 生成与校验 |
| 密码加密 | bcrypt | 4.x | 密码哈希与盐值 |
| 数据校验 | Pydantic | 2.x | 请求/响应模型校验 |
| 报表导出 | openpyxl / reportlab | — | Excel / PDF 导出 |
| 开发数据库 | SQLite | — | 零配置，开发便捷 |
| 生产数据库 | PostgreSQL | 15+ | 高并发，功能丰富 |

---

## 2. 系统架构

```
┌─────────────────────────────────────────────┐
│                  Vue3 前端                    │
│  (Vite + TypeScript + Element Plus + Pinia)  │
├─────────────────────────────────────────────┤
│                REST API 层                    │
│            (FastAPI + JWT 认证)               │
├──────┬──────┬──────┬──────┬────────┬────────┤
│ 认证  │ 仓库  │ 花卉  │ 库存  │  报表  │  系统  │
│ 模块  │ 模块  │ 模块  │ 模块  │  模块  │  模块  │
├──────┴──────┴──────┴──────┴────────┴────────┤
│           SQLAlchemy ORM + Alembic           │
├─────────────────────────────────────────────┤
│        SQLite (开发) / PostgreSQL (生产)       │
└─────────────────────────────────────────────┘
```

### 2.1 后端模块划分

| 模块 | 职责 | 核心功能 | 对应需求 |
|------|------|---------|---------|
| auth | 用户认证与权限 | 登录/登出、角色管理、权限控制、登录锁定 | AUTH, USR, ROLE |
| warehouse | 仓库与库位 | 基地管理、温室管理、区域划分、库位编码、容量校验 | GH, ZN, LOC |
| flower | 花卉主数据 | 品种管理、规格定义、批次管理 | FV, FB |
| inventory | 出入库操作 | 4种出入库类型、库存实时更新、流水记录、并发行锁、审核二次校验、作废回退校验 | ORD, INB, OTB, TRF, LOS, HND, INV |
| report | 报表统计 | 库存看板、出入库报表、损耗分析、导出 | RPT |
| system | 系统管理 | 员工管理、操作日志、系统配置 | STF, LOG |
| approval | 审批流程 | 审批链模板配置、审批实例管理、多级审批流转、审批快照 | APR, ORD-14~19 |

---

## 3. 数据模型

### 3.1 实体关系

```
用户(User) ──1:N──> 操作日志(OperationLog)
    │
    └── 属于 ──> 角色(Role) ──N:N──> 权限(Permission)

基地(Base) ──1:N──> 温室(Greenhouse) ──1:N──> 区域(Zone) ──1:N──> 库位(Location)

花卉品种(FlowerVariety) ──1:N──> 花卉批次(FlowerBatch)
                                    │
                                    ├── 当前库存(Inventory) ──> 库位(Location)
                                    │
                                    └── 出入库记录(StockMovement)
                                            │
                                            ├── 入库单(InboundOrder) ──1:N──> 入库明细(InboundItem)
                                            ├── 出库单(OutboundOrder) ──1:N──> 出库明细(OutboundItem)
                                            ├── 调拨单(TransferOrder) ──1:N──> 调拨明细(TransferItem)
                                            └── 报损单(LossOrder) ──1:N──> 报损明细(LossItem)

员工(Staff) ──> 被引用于各明细行的 staff_id（外键）+ handler_name（姓名快照）

审批链模板(ApprovalChain) ──1:N──> 审批链步骤(ApprovalChainStep)
    │
    └── 实例化 ──1:1──> 审批实例(ApprovalInstance) ──1:N──> 审批实例步骤(ApprovalInstanceStep)
                            │
                            └── 关联 ──> 单据（通过 order_type + order_id 多态关联）
```

### 3.2 用户与权限

| 实体 | 字段 | 约束 |
|------|------|------|
| User | id, username, password_hash, real_name, phone, role_id, is_active, login_fail_count, lock_until, created_at, updated_at | username 全局唯一；login_fail_count 记录连续登录失败次数；lock_until 锁定截止时间 |
| Role | id, code, name, description, is_preset, created_at | code 全局唯一；is_preset 标记预置角色不可删除 |
| Permission | id, code, name, module, created_at | code 全局唯一；module 按业务模块分组 |
| RolePermission | role_id, permission_id | 联合主键 |

**预置角色**：

| code | name | 说明 |
|------|------|------|
| admin | 管理员 | 系统最高权限 |
| warehouse_manager | 仓库管理员 | 日常出入库操作 |
| sales | 销售员 | 销售出库操作 |
| viewer | 查看者 | 只读查看 |

### 3.3 仓库体系

| 实体 | 字段 | 约束 |
|------|------|------|
| Base | id, name, address, manager_id, status(启用/停用), remark, created_at, updated_at | name 全局唯一 |
| Greenhouse | id, base_id, name, address, manager_id, status(启用/停用), remark, created_at, updated_at | name 全局唯一；base_id 外键关联 Base；列表接口动态计算 total_area(区域总面积)、total_capacity(库位总容量)、remaining_capacity(剩余库位=总容量-库存数量) |
| Zone | id, greenhouse_id, name, zone_type(种植区/暂存区/出货区/其他), area_size, remark, created_at, updated_at | 同一温室内 name 唯一 |
| Location | id, zone_id, code, name, capacity, remark, created_at, updated_at | code 全局唯一；capacity=0 表示不限；current_count 由 Inventory 汇总计算，不直接存储 |

**库位编码规则**：`{温室缩写}-{区域编号}-{序号}`，如 `GH1-Z01-001`

### 3.4 花卉数据

| 实体 | 字段 | 约束 |
|------|------|------|
| FlowerVariety | id, name, category(鲜切花/盆花/绿植/种苗/其他), color, specifications(JSON), unit(株/盆/扎/箱/其他), remark, created_at, updated_at | name 全局唯一；同类细分品种通过命名约定区分（如"杜鹃-春鹃"） |
| FlowerBatch | id, variety_id, batch_no, supplier, production_date, quantity, unit_price, status(活跃/完结/归档), remark, created_at, updated_at | batch_no 全局唯一；quantity 由各库位库存汇总，不可手动修改 |

**规格 JSON 示例**：
```json
{"pot_size": "15cm", "height": "40-50cm", "crown": "30cm"}
```

### 3.5 库存

| 实体 | 字段 | 约束 |
|------|------|------|
| Inventory | id, batch_id, location_id, quantity, status(正常/冻结/预警), created_at, updated_at | (batch_id, location_id) 联合唯一；quantity ≥ 0 |

**库存状态说明**：
- 正常：可正常出入库
- 冻结：管理员手动冻结，不可出库/调拨
- 预警：库存低于容量上限 10% 时自动标记

### 3.6 出入库单据（主表 + 明细行）

#### 单据状态流转

```
草稿 ──提交──> 待审核 ──审核通过──> 已审核（终态）
  │              │
  │              ├──审核驳回──> 已驳回 ──修改重提──> 待审核
  │              │
  └──作废──> 已作废  └──作废──> 已作废
                   
已审核 ──作废──> 已作废（需校验库存可回退，回退库存并写反向流水）
```

#### 入库单

| 实体 | 字段 | 约束 |
|------|------|------|
| InboundOrder | id, order_no, inbound_type(采购入库/生产入库), operator_id, total_quantity, total_price, supplier, status(草稿/待审核/已审核/已驳回/已作废), reject_reason, remark, created_at, updated_at | order_no 全局唯一；采购入库 supplier 必填 |
| InboundItem | id, order_id, batch_id, location_id, quantity, unit_price, staff_id, handler_name, remark | handler_name 不可为空 |

#### 出库单

| 实体 | 字段 | 约束 |
|------|------|------|
| OutboundOrder | id, order_no, outbound_type(销售出库/其他出库), operator_id, total_quantity, total_price, customer, status, reject_reason, remark, created_at, updated_at | 销售出库 customer 必填 |
| OutboundItem | id, order_id, batch_id, location_id, quantity, unit_price, staff_id, handler_name, remark | quantity ≤ 该批次在该库位的当前库存 |

#### 调拨单

| 实体 | 字段 | 约束 |
|------|------|------|
| TransferOrder | id, order_no, operator_id, total_quantity, status, reject_reason, remark, created_at, updated_at | — |
| TransferItem | id, order_id, batch_id, from_location_id, to_location_id, quantity, staff_id, handler_name, remark | from ≠ to；quantity ≤ 源库位库存 |

#### 报损单

| 实体 | 字段 | 约束 |
|------|------|------|
| LossOrder | id, order_no, operator_id, total_quantity, status, reject_reason, remark, created_at, updated_at | — |
| LossItem | id, order_id, batch_id, location_id, quantity, loss_type(根损/枯萎/病虫害/运输损伤/其他), staff_id, handler_name, reason, remark | reason ≥ 5 字符；quantity ≤ 库位库存 |

### 3.7 库存流水

| 实体 | 字段 | 约束 |
|------|------|------|
| StockMovement | id, movement_type(入库/出库/调拨/报损/作废回退), item_id, batch_id, from_location_id, to_location_id, quantity, staff_id, handler_name, operator_id, order_no, is_reversal(是否作废回退), remark, created_at | is_reversal 标记是否为作废回退的反向流水 |

### 3.8 员工

| 实体 | 字段 | 约束 |
|------|------|------|
| Staff | id, name, phone, department, status(在职/离职), remark, created_at | 同部门 name 唯一；被引用后不可删除，仅可标记离职 |

### 3.9 操作日志

| 实体 | 字段 | 约束 |
|------|------|------|
| OperationLog | id, user_id, action, module, detail, ip_address, created_at | 不可编辑、不可删除；保留至少 180 天 |

### 3.10 审批流程

#### 审批链模板

| 实体 | 字段 | 约束 |
|------|------|------|
| ApprovalChain | id, name, order_type(入库单/出库单/调拨单/报损单), is_active, created_at, updated_at | 同一 order_type 只能有一条 is_active=True 的记录 |

#### 审批链步骤

| 实体 | 字段 | 约束 |
|------|------|------|
| ApprovalChainStep | id, chain_id, step_no, step_name, approver_type(role/user), approver_id, created_at | chain_id + step_no 联合唯一；approver_type=role 时 approver_id 为角色ID，approver_type=user 时为用户ID |

#### 审批实例

| 实体 | 字段 | 约束 |
|------|------|------|
| ApprovalInstance | id, order_type, order_id, chain_id, current_step, total_steps, status(审批中/已通过/已驳回/已作废), created_at, updated_at | (order_type, order_id) 联合唯一 |

#### 审批实例步骤（快照）

| 实体 | 字段 | 约束 |
|------|------|------|
| ApprovalInstanceStep | id, instance_id, step_no, step_name, approver_type(role/user), approver_id, status(待审批/已通过/已驳回/已跳过), approver_user_id, approved_at | 从 ApprovalChainStep 快照创建；approver_user_id 为实际审批人用户ID |

### 3.11 关键数据约束

| 约束编号 | 约束描述 |
|---------|---------|
| DC-01 | 库存数量（Inventory.quantity）不可为负数 |
| DC-02 | 库位当前数量（Location.current_count）由 Inventory 汇总计算，非直接存储 |
| DC-03 | 单据编号全局唯一，由系统自动生成，格式：`{类型前缀}{年月日}{4位序号}` |
| DC-04 | 批次号全局唯一 |
| DC-05 | 基地名称、温室名称、品种名称全局唯一 |
| DC-06 | 同一温室内区域名称唯一 |
| DC-07 | 库位编码全局唯一 |
| DC-08 | 用户名全局唯一 |
| DC-09 | 经办人字段同时存储 staff_id（外键）和 handler_name（姓名快照），handler_name 在创建时从 Staff 表复制 |
| DC-10 | 批次状态由系统根据库存汇总自动维护，不可手动修改 |
| DC-11 | 单据编号序号使用数据库序列生成，保证并发唯一性 |
| DC-12 | 同一单据类型只能启用一条审批链（is_active=True 唯一） |
| DC-13 | 一张单据只有一条审批实例，order_type + order_id 联合唯一 |
| DC-14 | 审批实例步骤从审批链模板快照创建，模板修改不影响已有实例 |

---

## 4. API 设计

所有接口统一前缀 `/api/v1`，RESTful 风格，JWT Token 认证。

### 4.1 认证模块 `/api/v1/auth`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| POST | /login | 登录，返回 JWT；校验登录失败锁定 | AUTH-01, 05 |
| POST | /logout | 登出，记录日志 | AUTH-07 |
| GET | /me | 获取当前用户信息及权限 | — |
| PUT | /me/password | 修改密码，需验证旧密码 | AUTH-06 |

### 4.2 用户管理 `/api/v1/users`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 用户列表（分页、按用户名/角色/状态筛选） | USR-06 |
| GET | /simple-list | 活跃用户简要列表（id, username, real_name），用于经办人下拉选择 | HND-01 |
| POST | / | 创建用户 | USR-01 |
| GET | /{id} | 用户详情 | — |
| PUT | /{id} | 更新用户信息 | USR-04 |
| PUT | /{id}/reset-password | 重置密码 | USR-04 |
| PUT | /{id}/toggle-active | 禁用/启用用户 | USR-05 |

### 4.3 角色权限 `/api/v1/roles`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 角色列表 | ROLE-01, 02 |
| PUT | /{id}/permissions | 更新角色权限 | ROLE-03 |
| GET | /permissions | 权限列表（按模块分组） | ROLE-04 |

### 4.4 基地管理 `/api/v1/bases`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 基地列表 | BASE-05 |
| POST | / | 创建基地 | BASE-01 |
| GET | /{id} | 基地详情（含温室和库存统计） | BASE-06 |
| PUT | /{id} | 更新基地 | BASE-03 |
| DELETE | /{id} | 删除基地（校验无温室） | BASE-04 |

### 4.5 温室管理 `/api/v1/bases/{base_id}/greenhouses`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 温室列表 | GH-05 |
| POST | / | 创建温室 | GH-01 |
| GET | /{id} | 温室详情（含区域和库位统计） | GH-06 |
| PUT | /{id} | 更新温室 | GH-03 |
| DELETE | /{id} | 删除温室（校验无区域和库存） | GH-04 |

### 4.6 区域管理 `/api/v1/greenhouses/{gh_id}/zones`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 区域列表 | ZN-05 |
| POST | / | 创建区域，支持 location_count 参数自动创建指定数量的库位 | ZN-01 |
| PUT | /{id} | 更新区域 | — |
| DELETE | /{id} | 删除区域（校验无库位和库存） | ZN-04 |

### 4.7 库位管理 `/api/v1/zones/{zone_id}/locations`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 库位列表（含当前数量和使用率） | LOC-06 |
| POST | / | 创建库位 | LOC-01 |
| PUT | /{id} | 更新库位 | — |
| DELETE | /{id} | 删除库位（校验当前数量为0） | LOC-05 |

### 4.8 花卉品种 `/api/v1/flower-varieties`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 品种列表（分页、按分类/名称筛选） | FV-06 |
| POST | / | 创建品种 | FV-01 |
| GET | /{id} | 品种详情（含关联批次列表） | — |
| PUT | /{id} | 更新品种 | — |
| DELETE | /{id} | 删除品种（校验无批次） | FV-07 |

### 4.9 花卉批次 `/api/v1/flower-batches`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 批次列表（分页、按品种/供应商/状态筛选） | FB-05 |
| POST | / | 创建批次 | FB-01 |
| GET | /{id} | 批次详情（含各库位库存分布） | FB-04 |
| PUT | /{id} | 更新批次 | — |

### 4.10 员工管理 `/api/v1/staff`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 员工列表（支持按姓名/部门搜索） | STF-03 |
| POST | / | 创建员工 | STF-01 |
| PUT | /{id} | 更新员工 | — |
| PUT | /{id}/deactivate | 标记离职 | STF-04 |

### 4.11 入库单 `/api/v1/inbound-orders`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 入库单列表（分页、按状态/类型/日期/操作人筛选） | ORD-13 |
| POST | / | 创建入库单（含明细行），可保存为草稿 | ORD-04, INB-04, 05 |
| GET | /{id} | 入库单详情（含明细） | — |
| PUT | /{id} | 更新入库单（草稿/已驳回状态，仅创建人） | ORD-05, 07 |
| POST | /{id}/submit | 提交审核（草稿/已驳回 → 待审核） | ORD-03 |
| POST | /{id}/approve | 审核通过（库存变更，事务性操作） | ORD-10, 11, INB-07 |
| POST | /{id}/reject | 审核驳回（需填驳回原因） | ORD-03 |
| POST | /{id}/void | 作废单据（校验库存可回退后执行） | ORD-09, DC-10 |

### 4.12 出库单 `/api/v1/outbound-orders`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 出库单列表 | ORD-13 |
| POST | / | 创建出库单（含明细行），校验库存 | OTB-06, 04, 05 |
| GET | /{id} | 出库单详情 | — |
| PUT | /{id} | 更新出库单 | — |
| POST | /{id}/submit | 提交审核 | — |
| POST | /{id}/approve | 审核通过（库存扣减） | OTB-07 |
| POST | /{id}/reject | 审核驳回 | — |
| POST | /{id}/void | 作废（校验库存可回退后执行） | — |

### 4.13 调拨单 `/api/v1/transfer-orders`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 调拨单列表 | — |
| POST | / | 创建调拨单（校验源库位库存、目标库位容量） | TRF-02~04 |
| GET | /{id} | 调拨单详情 | — |
| PUT | /{id} | 更新调拨单 | — |
| POST | /{id}/submit | 提交审核 | — |
| POST | /{id}/approve | 审核通过（源-目标库存变更） | TRF-05 |
| POST | /{id}/reject | 审核驳回 | — |
| POST | /{id}/void | 作废 | — |

### 4.14 报损单 `/api/v1/loss-orders`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 报损单列表 | — |
| POST | / | 创建报损单（校验库存、报损原因≥5字符） | LOS-03, 04, 06 |
| GET | /{id} | 报损单详情 | — |
| PUT | /{id} | 更新报损单 | — |
| POST | /{id}/submit | 提交审核 | — |
| POST | /{id}/approve | 审核通过（库存扣减） | LOS-05 |
| POST | /{id}/reject | 审核驳回 | — |
| POST | /{id}/void | 作废 | — |

### 4.15 库存查询 `/api/v1/inventory`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 库存列表（按温室/区域/品种/批次/状态筛选） | INV-01, 05 |
| GET | /summary | 库存汇总统计（按温室/区域/品种） | INV-06 |
| GET | /movements | 出入库流水（分页、多条件筛选，支持 variety_id 按品种筛选） | INV-07 |
| PUT | /{id}/freeze | 冻结/解冻库存 | INV-03 |

### 4.16 报表 `/api/v1/reports`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | /dashboard | 仪表盘数据（库存概览、今日出入库、待审核数） | RPT-01, 02 |
| GET | /inbound-summary | 入库汇总报表 | RPT-03 |
| GET | /outbound-summary | 出库汇总报表 | RPT-03 |
| GET | /loss-analysis | 损耗分析报表 | RPT-04 |
| GET | /turnover | 库存周转分析 | RPT-05 |
| GET | /export | 导出报表（支持 Excel/PDF） | RPT-06, 07 |

### 4.17 操作日志 `/api/v1/logs`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 日志列表（按操作人/模块/日期筛选） | LOG-01~04 |

### 4.18 审批链管理 `/api/v1/approval-chains`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | / | 审批链列表（按单据类型筛选） | APR-01 |
| POST | / | 创建审批链（含步骤） | APR-01, 04 |
| GET | /{id} | 审批链详情（含步骤列表） | APR-01 |
| PUT | /{id} | 更新审批链（含步骤） | APR-04 |
| PUT | /{id}/toggle-active | 启用/禁用审批链 | APR-03 |
| DELETE | /{id} | 删除审批链（仅可删除未启用的） | APR-03 |

### 4.19 审批实例查询 `/api/v1/approval-instances`

| 方法 | 路径 | 说明 | 对应需求 |
|------|------|------|---------|
| GET | /{order_type}/{order_id} | 查询单据的审批实例及步骤详情 | APR-10, 11 |
| GET | /pending | 查询当前用户待审批的单据列表 | APR-14, 15 |

注意：审批操作（通过/驳回）仍通过各单据的 approve/reject 接口执行，审批链逻辑在后端服务层内部处理。

### 4.20 统一响应格式

```json
{
  "code": 200,
  "message": "success",
  "data": {},
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total": 100
  }
}
```

### 4.21 错误响应格式

```json
{
  "code": 400,
  "message": "库存不足，当前库存 50，出库数量 100",
  "detail": "VAL-10"
}
```

### 4.22 库存并发控制与审核校验

| 机制 | 说明 |
|------|------|
| 库存行锁 | 审核单据变更库存时，对涉及的 Inventory 行执行 `SELECT ... FOR UPDATE`，防止并发审核导致库存超卖 |
| 审核时二次校验 | 出库/调拨/报损单审核时，在行锁范围内再次校验库存充足性，若不足则审核失败返回错误 |
| 作废回退校验 | 入库单作废时，校验回退后库存不会为负数，若不足则拒绝作废 |
| 单据编号序列 | 使用数据库序列生成单据编号序号部分，保证并发唯一性 |

---

## 5. 前端设计

### 5.1 页面布局

```
┌──────────────────────────────────────────────┐
│  顶部导航栏（Logo + 用户信息 + 退出）          │
├────────┬─────────────────────────────────────┤
│        │                                     │
│  侧边  │           主内容区                   │
│  菜单  │                                     │
│        │  ┌─────────────────────────────┐    │
│  仪表盘 │  │  面包屑 + 操作按钮           │    │
│  基地   │
│  温室   │  ├─────────────────────────────┤    │
│  花卉   │  │                             │    │
│  入库   │  │  表格/表单/图表              │    │
│  出库   │  │                             │    │
│  调拨   │  │                             │    │
│  报损   │  │                             │    │
│  库存   │  │                             │    │
│  报表   │  │                             │    │
│  设置   │  │                             │    │
│        │  └─────────────────────────────┘    │
├────────┴─────────────────────────────────────┤
│  底部（版本号 + 版权）                         │
└──────────────────────────────────────────────┘
```

### 5.2 路由结构

| 路径 | 页面 | 权限 | 对应需求 |
|------|------|------|---------|
| /login | 登录页 | 公开 | AUTH-01 |
| / | 仪表盘 | 已登录 | RPT-01, 02 |
| /bases | 基地管理 | warehouse:view | BASE-01~06 |
| /bases/:id | 基地详情（温室+库存） | warehouse:view | BASE-06 |
| /bases/:id/greenhouses | 温室管理 | warehouse:view | GH-01~06 |
| /greenhouses/:id | 温室详情（区域+库位） | warehouse:view | GH-06 |
| /flowers | 花卉品种管理 | flower:view | FV-01~08 |
| /flowers/batches | 花卉批次管理 | flower:view | FB-01~06 |
| /inbound | 入库单列表 | inbound:view | INB-01~08 |
| /inbound/create | 新建入库单 | inbound:create | INB-04, 05 |
| /inbound/:id | 入库单详情 | inbound:view | — |
| /outbound | 出库单列表 | outbound:view | OTB-01~08 |
| /outbound/create | 新建出库单 | outbound:create | OTB-04, 05 |
| /outbound/:id | 出库单详情 | outbound:view | — |
| /transfer | 调拨单列表 | transfer:view | TRF-01~06 |
| /transfer/create | 新建调拨单 | transfer:create | TRF-02 |
| /loss | 报损单列表 | loss:view | LOS-01~06 |
| /loss/create | 新建报损单 | loss:create | LOS-03 |
| /inventory | 库存查询 | inventory:view | INV-01~08 |
| /reports | 报表中心 | report:view | RPT-01~07 |
| /settings/users | 用户管理 | system:manage | USR-01~06 |
| /settings/roles | 角色权限 | system:manage | ROLE-01~04 |
| /settings/staff | 员工管理 | system:manage | STF-01~04 |
| /settings/logs | 操作日志 | system:manage | LOG-01~05 |
| /settings/approval | 审批链管理 | system:manage | APR-01~08 |

### 5.3 核心交互流程

**入库流程**：
1. 点击「新建入库单」→ 选择入库类型（采购/生产）
2. 填写单据信息（供应商等）→ 添加明细行
3. 每行选择：花卉批次 → 入库库位 → 数量 → 经办人
4. 可「保存草稿」或「提交审核」
5. 管理员审核通过 → 库存自动增加 → 自动完成

**出库流程**：
1. 点击「新建出库单」→ 选择出库类型（销售/其他）
2. 添加明细行：选择批次 → 出库库位 → 数量 → 经办人
3. 系统校验库存是否充足
4. 可「保存草稿」或「提交审核」
5. 管理员审核通过 → 库存自动扣减 → 自动完成

**调拨流程**：
1. 新建调拨单 → 添加明细行
2. 每行选择：批次 → 源库位 → 目标库位 → 数量 → 经办人
3. 系统校验源库位库存、目标库位容量
4. 审核通过 → 源库位减库存 → 目标库位加库存 → 自动完成

**报损流程**：
1. 新建报损单 → 添加明细行
2. 每行选择：批次 → 库位 → 数量 → 报损类型 → 经办人 → 原因
3. 系统校验库存、报损原因≥5字符
4. 审核通过 → 库存扣减 → 自动完成

**作废流程**：
1. 管理员在单据详情页点击「作废」
2. 系统弹出确认对话框
3. 确认后：若已审核则回退库存，写反向流水
4. 单据状态变为「已作废」

### 5.4 前端项目结构

```
frontend/
├── public/
├── src/
│   ├── api/           # API 请求封装
│   │   ├── auth.ts
│   │   ├── users.ts
│   │   ├── roles.ts
│   │   ├── greenhouses.ts
│   │   ├── flowers.ts
│   │   ├── inventory.ts
│   │   ├── orders.ts
│   │   ├── reports.ts
│   │   ├── staff.ts
│   │   └── approval.ts
│   ├── assets/        # 静态资源
│   ├── components/    # 公共组件
│   │   ├── Layout/    # 布局组件（Sidebar, Header, Footer）
│   │   └── Common/    # 通用组件
│   │       ├── PageTable.vue      # 通用分页表格
│   │       ├── SearchForm.vue     # 通用搜索表单
│   │       ├── OrderForm.vue      # 单据表单（含明细行）
│   │       ├── OrderItemRow.vue   # 明细行组件
│   │       ├── HandlerSelect.vue  # 经办人选择（下拉+手动输入）
│   │       └── StatusTag.vue      # 状态标签
│   ├── composables/   # 组合式函数
│   │   ├── useAuth.ts
│   │   ├── usePermission.ts
│   │   └── usePagination.ts
│   ├── router/        # 路由配置
│   │   └── index.ts
│   ├── stores/        # Pinia 状态
│   │   ├── auth.ts
│   │   └── app.ts
│   ├── styles/        # 全局样式
│   ├── utils/         # 工具函数
│   │   ├── request.ts  # Axios 封装
│   │   └── format.ts   # 格式化工具
│   ├── views/         # 页面组件
│   │   ├── auth/
│   │   │   └── LoginView.vue
│   │   ├── dashboard/
│   │   │   └── DashboardView.vue
│   │   ├── base/
│   │   ├── greenhouse/
│   │   │   ├── GreenhouseList.vue
│   │   │   └── GreenhouseDetail.vue
│   │   ├── flower/
│   │   │   ├── VarietyList.vue
│   │   │   └── BatchList.vue
│   │   ├── inbound/
│   │   │   ├── InboundList.vue
│   │   │   ├── InboundForm.vue
│   │   │   └── InboundDetail.vue
│   │   ├── outbound/
│   │   │   ├── OutboundList.vue
│   │   │   ├── OutboundForm.vue
│   │   │   └── OutboundDetail.vue
│   │   ├── transfer/
│   │   │   ├── TransferList.vue
│   │   │   ├── TransferForm.vue
│   │   │   └── TransferDetail.vue
│   │   ├── loss/
│   │   │   ├── LossList.vue
│   │   │   ├── LossForm.vue
│   │   │   └── LossDetail.vue
│   │   ├── inventory/
│   │   │   └── InventoryView.vue
│   │   ├── report/
│   │   │   └── ReportView.vue
│   │   └── settings/
│   │       ├── UserList.vue
│   │       ├── RoleList.vue
│   │       ├── StaffList.vue
│   │       ├── LogList.vue
│   │       └── ApprovalChain.vue
│   ├── App.vue
│   └── main.ts
├── index.html
├── vite.config.ts
├── tsconfig.json
└── package.json
```

---

## 6. 后端项目结构

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 应用入口
│   ├── config.py            # 配置管理（环境变量）
│   ├── database.py          # 数据库连接与会话
│   ├── dependencies.py      # 依赖注入（认证、权限校验）
│   ├── models/              # SQLAlchemy 模型
│   │   ├── __init__.py
│   │   ├── user.py          # User, Role, Permission, RolePermission
│   │   ├── warehouse.py     # Greenhouse, Zone, Location
│   │   ├── flower.py        # FlowerVariety, FlowerBatch
│   │   ├── inventory.py     # Inventory, StockMovement
│   │   ├── order.py         # InboundOrder/Item, OutboundOrder/Item, TransferOrder/Item, LossOrder/Item
│   │   ├── approval.py     # ApprovalChain, ApprovalChainStep, ApprovalInstance, ApprovalInstanceStep
│   │   └── system.py        # Staff, OperationLog
│   ├── schemas/             # Pydantic 模型
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── warehouse.py
│   │   ├── flower.py
│   │   ├── inventory.py
│   │   ├── order.py
│   │   ├── report.py
│   │   ├── common.py        # 分页、响应等通用模型
│   │   └── approval.py
│   ├── api/                 # API 路由
│   │   ├── __init__.py
│   │   ├── v1/
│   │   │   ├── __init__.py  # 路由注册
│   │   │   ├── auth.py
│   │   │   ├── users.py
│   │   │   ├── roles.py
│   │   │   ├── bases.py
│   │   │   ├── greenhouses.py
│   │   │   ├── zones.py
│   │   │   ├── locations.py
│   │   │   ├── flowers.py
│   │   │   ├── batches.py
│   │   │   ├── inventory.py
│   │   │   ├── inbound.py
│   │   │   ├── outbound.py
│   │   │   ├── transfer.py
│   │   │   ├── loss.py
│   │   │   ├── reports.py
│   │   │   ├── staff.py
│   │   │   ├── logs.py
│   │   │   └── approval.py
│   ├── services/            # 业务逻辑层
│   │   ├── __init__.py
│   │   ├── auth.py          # 登录、Token、登录锁定
│   │   ├── warehouse.py     # 温室/区域/库位 CRUD + 删除校验
│   │   ├── flower.py        # 品种/批次 CRUD
│   │   ├── inventory.py     # 库存查询、冻结、预警
│   │   ├── order.py         # 单据创建/编辑/提交/审核/驳回/作废
│   │   ├── approval.py     # 审批链CRUD、审批实例创建、审批流转逻辑
│   │   └── report.py        # 报表统计与导出
│   └── utils/               # 工具函数
│       ├── __init__.py
│       ├── security.py      # JWT、密码加密、权限校验装饰器
│       ├── order_no.py      # 单据编号生成器
│       └── export.py        # 报表导出（Excel/PDF）
├── alembic/                 # 数据库迁移
│   ├── versions/
│   └── env.py
├── alembic.ini
├── requirements.txt
└── .env                     # 环境变量
```

---

## 7. 关键技术决策

### 7.1 库存变更事务

出入库审核通过时，库存变更和流水写入必须在同一数据库事务中完成，保证原子性（REL-01）：

```python
async def approve_order(order_id: int, db: AsyncSession):
    async with db.begin():
        # 1. 更新单据状态
        # 2. 变更库存（Inventory）
        # 3. 写入库存流水（StockMovement）
        # 4. 记录操作日志
```

### 7.2 作废回退机制

已审核单据作废时，需执行反向库存操作：

- 入库单作废 → 库存减少
- 出库单作废 → 库存增加
- 调拨单作废 → 源库位增加、目标库位减少
- 报损单作废 → 库存增加

每条反向流水标记 `is_reversal=True`，关联原单据号。

### 7.3 单据编号生成

采用数据库序列方案，格式：`{类型前缀}{YYYYMMDD}{4位序号}`

- 类型前缀：IN=入库、OUT=出库、TR=调拨、LS=报损
- 序号按天递增，每天从 0001 开始
- 使用数据库锁保证并发安全

### 7.3a 批次号自动生成

入库时选择"新建批次"，系统自动生成批次号，格式：`MV{品种ID3位}-{YYYYMMDD}-{4位序号}`

- 示例：`MV001-20260524-0001`
- 序号按同品种同日期递增，每天每品种从 0001 开始
- 使用数据库查询最大序号+1方式，在事务中保证唯一性
- 前端无需输入批次号，选择"新建批次"后自动生成

### 7.4 经办人数据源

经办人下拉数据来自用户管理模块（User 表），通过 `/api/v1/users/simple-list` 接口获取活跃用户列表。

- 前端经办人下拉使用 `el-select` + `filterable` + `allow-create`，支持从用户列表选择，也支持手动输入
- 明细行同时存储 staff_id（关联用户表）和 handler_name（姓名快照），确保用户改名后历史单据仍可追溯

### 7.5 库位当前数量计算

`Location.current_count` 不直接存储，通过查询 Inventory 表实时计算：

```python
@property
def current_count(self) -> int:
    return sum(inv.quantity for inv in self.inventories)
```

列表查询时使用 SQL 聚合避免 N+1 问题。

### 7.6 权限校验

- 前端：路由守卫 + 按钮级 v-if 判断
- 后端：依赖注入方式校验，每个 API 通过 `Depends(check_permission("module:action"))` 控制

### 7.7 登录锁定

User 表增加 `login_fail_count` 和 `lock_until` 字段：
- 每次登录失败 `login_fail_count += 1`
- 达到 5 次后设置 `lock_until = now + 30min`
- 登录时先检查是否在锁定期内
- 登录成功后重置 `login_fail_count = 0`

### 7.8 审批快照机制

审批实例创建时，将审批链模板的所有步骤复制到审批实例步骤表中（快照），后续审批操作只读快照表，不回查模板。这确保：

1. 审批链模板可随时修改，不影响运行中的审批实例
2. 审批过程完整可追溯，每步的审批人信息在快照中固定
3. 已驳回单据重新提交时，删除旧实例和快照，重新根据最新模板生成

```python
def create_approval_instance(db: Session, order_type: str, order_id: int):
    chain = get_active_chain(db, order_type)
    if not chain:
        return None  # 未配置审批链，走单级审核
    
    instance = ApprovalInstance(
        order_type=order_type,
        order_id=order_id,
        chain_id=chain.id,
        current_step=1,
        total_steps=len(chain.steps),
        status="审批中"
    )
    db.add(instance)
    
    for step in chain.steps:
        snapshot = ApprovalInstanceStep(
            instance_id=instance.id,
            step_no=step.step_no,
            step_name=step.step_name,
            approver_type=step.approver_type,
            approver_id=step.approver_id,
            status="待审批"
        )
        db.add(snapshot)
    
    db.flush()
    return instance
```

---

## 8. 系统初始化

### 8.1 默认数据

| 数据项 | 初始值 | 说明 |
|--------|--------|------|
| 管理员账号 | 用户名: admin, 密码: admin123 | 首次登录强制修改密码 |
| 预置角色 | 管理员、仓库管理员、销售员、查看者 | 不可删除 |
| 预置权限 | 按模块分组的权限码 | 与角色预关联 |

### 8.2 初始化脚本

系统部署时通过 Alembic 迁移自动创建表结构，并通过 seed 脚本插入默认数据：
- `alembic upgrade head`：创建/更新表结构
- `python -m app.seed`：插入默认角色、权限、管理员账号

---

# 第 9 章 统一响应规范与错误码体系

## 9.1 统一响应体结构

所有 API 接口统一返回以下 JSON 结构：

```json
{
  "code": 0,
  "message": "操作成功",
  "data": {},
  "request_id": "a1b2c3d4e5f6"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| code | int | 业务状态码，0 表示成功，非 0 表示错误 |
| message | string | 人类可读的消息提示 |
| data | any | 响应数据体，成功时为业务数据，错误时为 null |
| request_id | string | 请求追踪 ID，仅在错误响应中返回 |

## 9.2 业务状态码体系

### 成功状态
| 码值 | 含义 |
|------|------|
| 0 | 操作成功 |

### 客户端错误（4xxxx）
| 码值 | 常量名 | 含义 | HTTP 状态码 |
|------|--------|------|------------|
| 40001 | PARAM_VALIDATION_FAILED | 参数校验失败 | 400 |
| 40002 | RESOURCE_NOT_FOUND | 资源不存在 | 404 |
| 40003 | RESOURCE_ALREADY_EXISTS | 资源已存在 | 409 |
| 40004 | INVALID_STATE | 当前状态不允许此操作 | 400 |
| 40005 | INSUFFICIENT_STOCK | 库存不足 | 400 |
| 40006 | LOCATION_CAPACITY_EXCEEDED | 库位容量不足 | 400 |
| 40007 | CANNOT_AUDIT_OWN_ORDER | 不能审核自己创建的单据 | 400 |
| 40008 | NOT_ORDER_CREATOR | 仅创建人可操作 | 403 |
| 40009 | ACCOUNT_DISABLED | 账号已被禁用 | 403 |
| 40010 | ACCOUNT_LOCKED | 账号已锁定 | 403 |
| 40011 | INVALID_CREDENTIALS | 用户名或密码错误 | 401 |
| 40012 | OLD_PASSWORD_INCORRECT | 旧密码错误 | 400 |
| 40013 | CANNOT_DISABLE_SELF | 不能禁用自己 | 400 |
| 40014 | SUPPLIER_REQUIRED | 采购入库时供应商必填 | 400 |
| 40015 | CUSTOMER_REQUIRED | 销售出库时客户必填 | 400 |
| 40016 | LOSS_REASON_TOO_SHORT | 报损原因至少5个字符 | 400 |
| 40017 | SOURCE_TARGET_SAME | 源库位和目标库位不能相同 | 400 |
| 40018 | CANNOT_DELETE_WITH_CHILDREN | 存在关联数据，无法删除 | 400 |
| 40019 | CANNOT_DELETE_WITH_STOCK | 存在库存，无法删除 | 400 |
| 40020 | CANNOT_VOID_COMPLETED | 已完成的单据不可作废 | 400 |
| 40021 | ORDER_ALREADY_VOIDED | 该单据已作废 | 400 |
| 40022 | CANNOT_ROLLBACK_NO_INVENTORY | 无库存记录，无法回退 | 400 |
| 40023 | CANNOT_ROLLBACK_NEGATIVE | 当前库存不足，无法回退 | 400 |
| 40024 | BATCH_NOT_FOUND_IN_LOCATION | 该批次在此库位无库存 | 400 |
| 40025 | STAFF_REFERENCED_CANNOT_DELETE | 员工已被引用，无法删除 | 400 |
| 40026 | AT_LEAST_ONE_ADMIN | 系统至少保留一个活跃管理员 | 400 |
| 40027 | PASSWORD_REQUIREMENT_NOT_MET | 密码需包含字母和数字，长度6-32位 | 400 |
| 40028 | APPROVAL_CHAIN_ACTIVE_EXISTS | 该单据类型已存在启用的审批链 | 409 |
| 40029 | NOT_CURRENT_APPROVER | 您不是当前步骤的审批人 | 403 |
| 40030 | APPROVAL_REJECT_REASON_REQUIRED | 驳回原因必填 | 400 |

### 认证错误（40xxx）
| 码值 | 常量名 | 含义 | HTTP 状态码 |
|------|--------|------|------------|
| 40100 | UNAUTHORIZED | 未认证 | 401 |
| 40101 | TOKEN_INVALID | 无效的认证凭据 | 401 |
| 40102 | TOKEN_EXPIRED | 认证已过期 | 401 |
| 40300 | FORBIDDEN | 无权限访问 | 403 |

### 服务端错误（5xxxx）
| 码值 | 常量名 | 含义 | HTTP 状态码 |
|------|--------|------|------------|
| 50001 | INTERNAL_ERROR | 服务器内部错误 | 500 |
| 50002 | DATABASE_ERROR | 数据库操作失败 | 500 |

## 9.3 前端判断规则

前端统一通过 `code` 字段判断请求结果，不依赖 HTTP 状态码或 message 文本：

```typescript
// 响应拦截器核心逻辑
if (res.code === 0) {
  return res.data  // 成功，返回 data
}

// 认证类错误 → 跳转登录
if ([40100, 40101, 40102].includes(res.code)) {
  logout()
  router.push('/login')
}

// 账号锁定 → 显示锁定信息
if (res.code === 40010) {
  ElMessage.error(res.message)
}

// 权限不足
if (res.code === 40300) {
  ElMessage.error('无权限访问')
}

// 其他业务错误 → 显示 message
ElMessage.error(res.message)
```

## 9.4 后端实现

### 核心文件
- `app/core/exceptions.py` — ErrorCode 枚举 + BusinessException 异常类
- `app/core/response.py` — ApiResponse 统一响应体 + success/success_page/error 辅助函数
- `app/core/logging_middleware.py` — 请求日志中间件（自动生成 request_id、记录请求/响应耗时）
- `app/main.py` — 全局异常处理器（BusinessException、RequestValidationError、Exception）

### 使用方式

```python
# 成功返回
return success(data=user_dict)
return success_page(items=[...], total=100, page=1, page_size=20)
return success(message="删除成功")

# 业务异常
raise BusinessException(ErrorCode.RESOURCE_NOT_FOUND, "用户不存在")
raise BusinessException(ErrorCode.INSUFFICIENT_STOCK, "库存不足")
```

## 9.5 日志系统

### 请求日志格式
```
2026-05-24 10:30:15 | INFO    | app | [a1b2c3d4e5f6] --> GET /api/v1/auth/login
2026-05-24 10:30:15 | WARNING | app | [a1b2c3d4e5f6] BusinessException: code=40011, message=用户名或密码错误
2026-05-24 10:30:16 | INFO    | app | [a1b2c3d4e5f6] <-- GET /api/v1/auth/login 401 (125ms)
```

### 日志级别
- INFO：正常请求接收和响应
- WARNING：业务异常（4xxxx 错误码）、参数校验失败
- ERROR：未捕获的服务端异常（5xxxx 错误码）

### request_id 传递
- 每个请求自动生成 12 位 request_id
- 支持客户端通过 `X-Request-ID` 请求头传入
- 错误响应中包含 request_id 字段，便于问题追踪
- 响应头 `X-Request-ID` 返回给客户端
