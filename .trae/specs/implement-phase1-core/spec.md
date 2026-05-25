# Phase 1 核心功能实现 Spec

## Why
花卉温室出入库系统目前仅有需求文档和架构文档，尚无可运行的代码。Phase 1 需要实现系统核心功能：用户认证与权限、四级仓库体系（基地/温室/区域/库位）、花卉品种与批次管理、基础入库和出库操作，使系统能够支撑最基本的出入库业务流程。

## What Changes
- 搭建前后端项目脚手架（FastAPI + Vue3 + TypeScript + Element Plus）
- 实现用户认证与 RBAC 权限系统（JWT Token、4 个预置角色、权限中间件）
- 实现四级仓库体系 CRUD（基地→温室→区域→库位，含删除校验和容量校验）
- 实现花卉品种管理（CRUD + 规格键值对 + 分类枚举 + 命名约定）
- 实现花卉批次管理（CRUD + 状态生命周期 + 供应商下拉+手动输入）
- 实现入库单全流程（创建→提交→审核→库存变更，含经办人机制）
- 实现出库单全流程（创建→提交→审核→库存扣减，含库存校验）
- 实现库存并发控制（审核时行锁 + 二次校验 + 作废回退校验）
- 实现员工管理（CRUD + 经办人下拉+手动输入自动创建）
- 实现操作日志（关键操作自动留痕）
- 实现系统初始化（默认管理员账号 + 预置角色权限 + seed 脚本）
- **BREAKING**: 无，首次实现

## Impact
- Affected specs: 无（首次创建）
- Affected code: 全部为新增代码，涉及后端 6 个模块（auth/warehouse/flower/inventory/report/system）和前端全部页面

## ADDED Requirements

### Requirement: 项目脚手架搭建
系统 SHALL 提供完整的前后端项目结构，后端使用 FastAPI + SQLAlchemy + Alembic，前端使用 Vue3 + TypeScript + Element Plus + Pinia。

#### Scenario: 后端项目初始化
- **WHEN** 开发者执行后端启动命令
- **THEN** FastAPI 服务在 8000 端口启动，`/api/v1/docs` 可访问 Swagger 文档

#### Scenario: 前端项目初始化
- **WHEN** 开发者执行前端启动命令
- **THEN** Vite 开发服务器在 5173 端口启动，浏览器可访问登录页

### Requirement: 用户认证与权限（AUTH, USR, ROLE）
系统 SHALL 提供 JWT Token 认证和基于角色的访问控制（RBAC），包含 4 个预置角色和权限码粒度的权限管理。

#### Scenario: 用户登录
- **WHEN** 用户提交正确的用户名和密码
- **THEN** 返回 JWT Token，记录登录日志

#### Scenario: 登录失败锁定
- **WHEN** 用户连续 5 次登录失败
- **THEN** 账号锁定 30 分钟，提示"账号已锁定"

#### Scenario: 权限校验
- **WHEN** 用户访问无权限的 API
- **THEN** 返回 403 Forbidden

#### Scenario: 默认管理员账号
- **WHEN** 系统首次部署执行 seed 脚本
- **THEN** 自动创建 admin/admin123 账号，首次登录强制修改密码

### Requirement: 四级仓库体系（BASE, GH, ZN, LOC）
系统 SHALL 支持基地→温室→区域→库位四级仓库结构，每级支持 CRUD 操作，删除时有级联校验。

#### Scenario: 创建温室
- **WHEN** 管理员在指定基地下创建温室
- **THEN** 温室创建成功，base_id 正确关联

#### Scenario: 删除基地校验
- **WHEN** 管理员删除下有温室的基地
- **THEN** 拒绝删除，提示"该基地下存在温室，无法删除"

#### Scenario: 库位容量校验
- **WHEN** 入库数量超过库位容量上限
- **THEN** 拒绝入库，提示"库位容量不足"

### Requirement: 花卉品种管理（FV）
系统 SHALL 支持花卉品种的 CRUD，品种名称全局唯一，规格参数为 JSON 键值对形式，分类选择后自动填充规格模板。

#### Scenario: 创建品种
- **WHEN** 管理员创建品种"杜鹃-春鹃"，选择分类"盆花"
- **THEN** 品种创建成功，规格区域自动填充盆花模板（花盆大小、株高、冠幅）

#### Scenario: 品种名称唯一性校验
- **WHEN** 创建已存在的品种名称
- **THEN** 返回错误"品种名称已存在"

#### Scenario: 删除品种校验
- **WHEN** 删除下有批次的品种
- **THEN** 拒绝删除，提示"该品种下存在批次，无法删除"

### Requirement: 花卉批次管理（FB）
系统 SHALL 支持花卉批次的 CRUD，批次有状态生命周期（活跃→完结→归档），供应商支持下拉选择+手动输入。

#### Scenario: 创建批次
- **WHEN** 仓库管理员创建批次，选择品种、填写批次号
- **THEN** 批次创建成功，状态为"活跃"

#### Scenario: 批次自动完结
- **WHEN** 活跃批次在各库位的库存汇总变为 0
- **THEN** 批次状态自动变为"完结"

#### Scenario: 供应商手动输入
- **WHEN** 在供应商字段手动输入新名称"新供应商"
- **THEN** 系统自动将"新供应商"记入供应商列表，后续可下拉选择

### Requirement: 入库单全流程（INB）
系统 SHALL 支持采购入库和生产入库，单据状态流转为草稿→待审核→已审核/已驳回/已作废，审核通过后自动增加库存。

#### Scenario: 创建入库单
- **WHEN** 仓库管理员创建入库单，添加明细行（品种、批次、库位、数量、经办人）
- **THEN** 入库单创建成功，状态为"草稿"

#### Scenario: 提交审核
- **WHEN** 仓库管理员提交入库单
- **THEN** 状态变为"待审核"

#### Scenario: 审核通过
- **WHEN** 管理员审核通过入库单
- **THEN** 状态变为"已审核"，对应库位库存增加，写入库存流水

#### Scenario: 审核时库存二次校验（出库场景）
- **WHEN** 管理员审核出库单时，库存已被其他单据扣减导致不足
- **THEN** 审核失败，提示"库存已变更，当前库存 N，出库数量 M"

### Requirement: 出库单全流程（OTB）
系统 SHALL 支持销售出库和其他出库，审核通过后自动扣减库存，审核时进行库存二次校验。

#### Scenario: 创建销售出库单
- **WHEN** 销售员创建销售出库单，填写客户信息
- **THEN** 出库单创建成功，明细行指定批次和库位

#### Scenario: 出库库存校验
- **WHEN** 出库数量超过该批次在该库位的库存
- **THEN** 返回错误，提示库存不足

### Requirement: 库存并发控制（INV-09, INV-10）
系统 SHALL 在审核单据变更库存时对 Inventory 行加数据库行锁，审核时二次校验库存充足性。

#### Scenario: 并发审核防超卖
- **WHEN** 两个管理员同时审核涉及同一库存行的出库单
- **THEN** 先到的审核成功，后到的审核因库存不足而失败

### Requirement: 作废回退安全（ORD-08）
系统 SHALL 支持已审核单据的作废操作，作废前校验库存可回退，回退后写入反向流水。

#### Scenario: 入库单作废
- **WHEN** 管理员作废已审核的入库单
- **THEN** 回退库存，写入反向流水（is_reversal=True）

#### Scenario: 作废回退库存不足
- **WHEN** 管理员作废入库单，但当前库存不足以回退
- **THEN** 拒绝作废，提示"当前库存不足，无法回退"

### Requirement: 经办人机制（HND）
系统 SHALL 支持每行明细独立指定经办人，经办人同时存储 staff_id 和 handler_name，支持下拉选择+手动输入。

#### Scenario: 经办人下拉选择
- **WHEN** 用户在经办人字段下拉选择已有员工
- **THEN** staff_id 和 handler_name 同时填入

#### Scenario: 经办人手动输入
- **WHEN** 用户手动输入新姓名"赵师傅"
- **THEN** 系统自动创建 Staff 记录，staff_id 和 handler_name 同时填入

### Requirement: 员工管理（STF）
系统 SHALL 支持员工的 CRUD，员工与用户独立存在，被引用后不可删除仅可标记离职。

#### Scenario: 创建员工
- **WHEN** 管理员创建员工记录
- **THEN** 员工可在经办人下拉列表中被选择

### Requirement: 操作日志（LOG）
系统 SHALL 自动记录关键操作日志，日志不可编辑不可删除。

#### Scenario: 登录日志
- **WHEN** 用户登录成功
- **THEN** 自动记录操作日志（模块：认证，动作：登录）

#### Scenario: 单据审核日志
- **WHEN** 管理员审核通过入库单
- **THEN** 自动记录操作日志（模块：入库，动作：审核，详情含单据号）

## MODIFIED Requirements
无（首次实现）

## REMOVED Requirements
无（首次实现）
