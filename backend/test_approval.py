import requests
import json

BASE = "http://localhost:8000/api/v1"

r = requests.post(f"{BASE}/auth/login", json={"username": "admin", "password": "admin123"})
token = r.json()["data"]["access_token"]
headers = {"Authorization": f"Bearer {token}"}
print("1. Admin登录成功")

r = requests.get(f"{BASE}/roles", headers=headers)
roles = r.json().get("data", [])
wh_role = next((r for r in roles if r.get("code") == "warehouse_manager"), None)
wh_role_id = wh_role["id"] if wh_role else 2
print(f"2. 仓库管理员角色ID: {wh_role_id}")

for uname, rname in [("wh_creator", "创建人库管"), ("wh_approver", "审批人库管")]:
    r = requests.get(f"{BASE}/users", headers=headers)
    users_list = r.json().get("data", {}).get("items", [])
    exists = next((u for u in users_list if u.get("username") == uname), None)
    if not exists:
        r = requests.post(f"{BASE}/users", json={"username": uname, "password": "test123", "role_id": wh_role_id, "real_name": rname}, headers=headers)
        print(f"3. 创建用户 {uname}: {r.json().get('code')}")

r = requests.post(f"{BASE}/auth/login", json={"username": "wh_creator", "password": "test123"})
creator_headers = {"Authorization": f"Bearer {r.json()['data']['access_token']}"}
print("4. 创建人登录成功")

r = requests.post(f"{BASE}/auth/login", json={"username": "wh_approver", "password": "test123"})
approver_headers = {"Authorization": f"Bearer {r.json()['data']['access_token']}"}
print("5. 审批人登录成功")

r = requests.get(f"{BASE}/approval-chains", params={"order_type": "入库单"}, headers=headers)
chains = r.json().get("data", [])
for c in chains:
    if c.get("is_active"):
        requests.put(f"{BASE}/approval-chains/{c['id']}/toggle-active", headers=headers)
        print(f"6. 禁用旧审批链 ID={c['id']}")

chain_data = {
    "name": "入库单审批链",
    "order_type": "入库单",
    "is_active": True,
    "steps": [
        {"step_no": 1, "step_name": "仓库主管审批", "approver_type": "role", "approver_id": wh_role_id},
        {"step_no": 2, "step_name": "总经理审批", "approver_type": "user", "approver_id": 1},
    ],
}
r = requests.post(f"{BASE}/approval-chains", json=chain_data, headers=headers)
result = r.json()
if result.get("code") != 0:
    print(f"7. 创建审批链失败: {result}")
    exit(1)
print("7. 创建2步审批链成功")

r = requests.get(f"{BASE}/flower-varieties", headers=headers)
vdata = r.json().get("data")
if isinstance(vdata, dict):
    varieties = vdata.get("items", [])
elif isinstance(vdata, list):
    varieties = vdata
else:
    varieties = []
if not varieties:
    print("无品种数据")
    exit(0)
variety = varieties[0]

r = requests.get(f"{BASE}/flower-batches", params={"variety_id": variety["id"]}, headers=headers)
bdata = r.json().get("data")
if isinstance(bdata, dict):
    batches = bdata.get("items", [])
elif isinstance(bdata, list):
    batches = bdata
else:
    batches = []
if not batches:
    print("无批次数据")
    exit(0)
batch = batches[0]

r = requests.get(f"{BASE}/inventory", headers=headers)
idata = r.json().get("data")
if isinstance(idata, dict):
    inv_items = idata.get("items", [])
elif isinstance(idata, list):
    inv_items = idata
else:
    inv_items = []
location_id = inv_items[0]["location_id"] if inv_items else 1

order_data = {
    "inbound_type": "采购入库",
    "supplier": "审批流程测试",
    "items": [{"batch_id": batch["id"], "location_id": location_id, "quantity": 5, "unit_price": 10.0, "handler_name": "测试经办人"}],
}
r = requests.post(f"{BASE}/inbound-orders", json=order_data, headers=creator_headers)
result = r.json()
order_id = result["data"]["id"]
order_no = result["data"]["order_no"]
print(f"8. 创建入库单: {order_no}, ID={order_id}")

r = requests.post(f"{BASE}/inbound-orders/{order_id}/submit", headers=creator_headers)
print(f"9. 提交审核: {r.json().get('code')}")

r = requests.get(f"{BASE}/approval-chains/instances/入库单/{order_id}", headers=headers)
inst = r.json()["data"]
print(f"10. 审批实例: status={inst['status']}, current_step={inst['current_step']}, total={inst['total_steps']}")
for s in inst.get("steps", []):
    print(f"    步骤{s['step_no']}: {s['step_name']} ({s['approver_type']}:{s['approver_id']}) - {s['status']}")

print("\n--- 第1步：仓库主管审批（wh_approver，拥有warehouse_manager角色）---")
r = requests.post(f"{BASE}/inbound-orders/{order_id}/approve", headers=approver_headers)
result = r.json()
print(f"11. 第1步审批: code={result.get('code')}, msg={result.get('message')}")

r = requests.get(f"{BASE}/inbound-orders/{order_id}", headers=headers)
print(f"    入库单状态: {r.json()['data']['status']}")

r = requests.get(f"{BASE}/approval-chains/instances/入库单/{order_id}", headers=headers)
inst = r.json()["data"]
print(f"    审批实例: status={inst['status']}, current_step={inst['current_step']}")
for s in inst.get("steps", []):
    print(f"    步骤{s['step_no']}: {s['step_name']} - {s['status']}")

print("\n--- 第2步：总经理审批（admin，指定用户审批）---")
r = requests.post(f"{BASE}/inbound-orders/{order_id}/approve", headers=headers)
result = r.json()
print(f"12. 第2步审批: code={result.get('code')}, msg={result.get('message')}")

r = requests.get(f"{BASE}/inbound-orders/{order_id}", headers=headers)
result = r.json()
print(f"    入库单状态: {result['data']['status']}")

r = requests.get(f"{BASE}/approval-chains/instances/入库单/{order_id}", headers=headers)
inst = r.json()["data"]
print(f"    审批实例: status={inst['status']}")
for s in inst.get("steps", []):
    approver = s.get("approver_user_name", "")
    print(f"    步骤{s['step_no']}: {s['step_name']} - {s['status']}" + (f" (审批人: {approver})" if approver else ""))

print("\n--- 测试驳回流程 ---")
order_data2 = {
    "inbound_type": "采购入库",
    "supplier": "驳回测试",
    "items": [{"batch_id": batch["id"], "location_id": location_id, "quantity": 3, "unit_price": 8.0, "handler_name": "测试经办人"}],
}
r = requests.post(f"{BASE}/inbound-orders", json=order_data2, headers=creator_headers)
order_id2 = r.json()["data"]["id"]
print(f"13. 创建入库单2: ID={order_id2}")

r = requests.post(f"{BASE}/inbound-orders/{order_id2}/submit", headers=creator_headers)
print(f"14. 提交审核: {r.json().get('code')}")

r = requests.post(f"{BASE}/inbound-orders/{order_id2}/reject", json={"reject_reason": "数量有误，请核实"}, headers=approver_headers)
result = r.json()
print(f"15. 第1步驳回: code={result.get('code')}, msg={result.get('message')}")

r = requests.get(f"{BASE}/inbound-orders/{order_id2}", headers=headers)
result = r.json()
print(f"    入库单状态: {result['data']['status']}, 驳回原因: {result['data'].get('reject_reason')}")

r = requests.get(f"{BASE}/approval-chains/instances/入库单/{order_id2}", headers=headers)
inst = r.json()["data"]
print(f"    审批实例: status={inst['status']}")
for s in inst.get("steps", []):
    print(f"    步骤{s['step_no']}: {s['step_name']} - {s['status']}")

print("\n=== 端到端测试完成 ===")
