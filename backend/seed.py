"""
初始化数据脚本
- 预置角色和权限码
- 默认管理员账号
"""

from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.auth import User, Role, Permission, RolePermission

# 预置角色
PRESET_ROLES = [
    {"code": "admin", "name": "管理员", "description": "系统管理员，拥有所有权限"},
    {"code": "warehouse_manager", "name": "仓库管理员", "description": "仓库管理员，管理出入库操作"},
    {"code": "sales", "name": "销售员", "description": "销售员，查看库存和出库操作"},
    {"code": "viewer", "name": "查看者", "description": "只读查看者，仅查看权限"},
]

# 权限码（按模块分组）
PRESET_PERMISSIONS = {
    "auth": [
        {"code": "auth:user:list", "name": "查看用户列表"},
        {"code": "auth:user:create", "name": "创建用户"},
        {"code": "auth:user:update", "name": "编辑用户"},
        {"code": "auth:role:list", "name": "查看角色列表"},
        {"code": "auth:role:update", "name": "编辑角色权限"},
    ],
    "warehouse": [
        {"code": "warehouse:view", "name": "查看仓库"},
        {"code": "warehouse:manage", "name": "管理仓库"},
    ],
    "flower": [
        {"code": "flower:view", "name": "查看花卉"},
        {"code": "flower:manage", "name": "管理花卉"},
    ],
    "inbound": [
        {"code": "inbound:view", "name": "查看入库单"},
        {"code": "inbound:create", "name": "创建入库单"},
        {"code": "inbound:audit", "name": "审核入库单"},
    ],
    "outbound": [
        {"code": "outbound:view", "name": "查看出库单"},
        {"code": "outbound:create", "name": "创建出库单"},
        {"code": "outbound:audit", "name": "审核出库单"},
    ],
    "transfer": [
        {"code": "transfer:view", "name": "查看调拨单"},
        {"code": "transfer:create", "name": "创建调拨单"},
        {"code": "transfer:audit", "name": "审核调拨单"},
    ],
    "loss": [
        {"code": "loss:view", "name": "查看报损单"},
        {"code": "loss:create", "name": "创建报损单"},
        {"code": "loss:audit", "name": "审核报损单"},
    ],
    "inventory": [
        {"code": "inventory:view", "name": "查看库存"},
    ],
    "report": [
        {"code": "report:view", "name": "查看报表"},
    ],
    "system": [
        {"code": "system:staff", "name": "管理员工"},
        {"code": "system:log", "name": "查看日志"},
        {"code": "approval:manage", "name": "审批链管理", "module": "系统管理"},
    ],
}

# 角色对应的权限映射
ROLE_PERMISSIONS = {
    "admin": ["*"],  # 管理员拥有所有权限
    "warehouse_manager": [
        "warehouse:view", "warehouse:manage",
        "flower:view", "flower:manage",
        "inbound:view", "inbound:create",
        "outbound:view",
        "transfer:view", "transfer:create",
        "loss:view", "loss:create",
        "inventory:view",
        "system:staff",
    ],
    "sales": [
        "warehouse:view",
        "flower:view",
        "outbound:view", "outbound:create",
        "inventory:view",
    ],
    "viewer": [
        "warehouse:view",
        "flower:view",
        "inventory:view",
        "report:view",
    ],
}

# 默认管理员账号
DEFAULT_ADMIN = {
    "username": "admin",
    "password": "admin123",
    "role": "admin",
}


def seed():
    """执行初始化数据写入"""
    db = SessionLocal()
    try:
        # 1. 创建所有权限记录
        print("创建权限记录...")
        perm_map = {}  # code -> Permission 对象
        for module, perms in PRESET_PERMISSIONS.items():
            for perm_data in perms:
                existing = db.query(Permission).filter(Permission.code == perm_data["code"]).first()
                if existing:
                    perm_map[perm_data["code"]] = existing
                else:
                    perm = Permission(
                        code=perm_data["code"],
                        name=perm_data["name"],
                        module=module,
                    )
                    db.add(perm)
                    db.flush()
                    perm_map[perm_data["code"]] = perm
        db.commit()
        print(f"  权限记录: {len(perm_map)} 条")

        # 2. 创建所有角色记录
        print("创建角色记录...")
        role_map = {}  # code -> Role 对象
        for role_data in PRESET_ROLES:
            existing = db.query(Role).filter(Role.code == role_data["code"]).first()
            if existing:
                role_map[role_data["code"]] = existing
            else:
                role = Role(
                    code=role_data["code"],
                    name=role_data["name"],
                    description=role_data["description"],
                    is_preset=True,
                )
                db.add(role)
                db.flush()
                role_map[role_data["code"]] = role
        db.commit()
        print(f"  角色记录: {len(role_map)} 条")

        # 3. 关联角色与权限
        print("关联角色与权限...")
        for role_code, perm_codes in ROLE_PERMISSIONS.items():
            role = role_map[role_code]
            if "*" in perm_codes:
                # 管理员拥有所有权限
                perm_ids = [p.id for p in perm_map.values()]
            else:
                perm_ids = [perm_map[code].id for code in perm_codes if code in perm_map]

            for perm_id in perm_ids:
                existing = db.query(RolePermission).filter(
                    RolePermission.role_id == role.id,
                    RolePermission.permission_id == perm_id,
                ).first()
                if not existing:
                    db.add(RolePermission(role_id=role.id, permission_id=perm_id))
        db.commit()
        print("  角色权限关联完成")

        # 4. 创建默认管理员用户
        print("创建默认管理员账号...")
        admin_role = role_map[DEFAULT_ADMIN["role"]]
        existing_admin = db.query(User).filter(User.username == DEFAULT_ADMIN["username"]).first()
        if not existing_admin:
            admin = User(
                username=DEFAULT_ADMIN["username"],
                password_hash=get_password_hash(DEFAULT_ADMIN["password"]),
                real_name="系统管理员",
                role_id=admin_role.id,
                must_change_password=True,
            )
            db.add(admin)
            db.commit()
            print(f"  管理员账号: {DEFAULT_ADMIN['username']} (首次登录需修改密码)")
        else:
            print("  管理员账号已存在，跳过")

        print("\n初始化数据完成!")

    except Exception as e:
        db.rollback()
        print(f"初始化数据失败: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
