import requests
import json
import sys

BASE = 'http://127.0.0.1:8000/api/v1'

r = requests.post(f'{BASE}/auth/login', json={'username': 'admin', 'password': 'admin123'})
resp = r.json()
if resp.get('code') != 0:
    print(f'登录失败: {resp}')
    sys.exit(1)
token = resp['data']['access_token']
headers = {'Authorization': f'Bearer {token}'}
print('1. 登录成功')


def api_post(url, data):
    r = requests.post(f'{BASE}{url}', headers=headers, json=data)
    resp = r.json()
    if resp.get('code') == 0:
        return resp.get('data')
    print(f'  API POST {url} 错误: {resp.get("message", resp)}')
    return None


def api_get(url, params=None):
    r = requests.get(f'{BASE}{url}', headers=headers, params=params)
    resp = r.json()
    if resp.get('code') == 0:
        return resp.get('data')
    print(f'  API GET {url} 错误: {resp.get("message", resp)}')
    return None


def extract_items(data):
    if data is None:
        return []
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return data.get('items', data.get('records', []))
    return []


def find_by(data, key, value):
    for item in extract_items(data):
        if item.get(key) == value:
            return item
    return None


def find_or_create(get_url, get_params, create_url, create_data, name_key='name', name_value=None):
    data = api_get(get_url, get_params)
    item = find_by(data, name_key, name_value or create_data.get(name_key))
    if item:
        return item
    result = api_post(create_url, create_data)
    return result


base = find_or_create(
    '/bases', {'name': '昆明基地', 'page': 1, 'page_size': 10},
    '/bases', {'name': '昆明基地', 'address': '昆明市呈贡区斗南街道', 'remark': '主基地'},
    name_value='昆明基地',
)
if not base:
    print('2. 基地获取/创建失败，退出')
    sys.exit(1)
base_id = base['id']
print(f'2. 基地: 昆明基地 id={base_id}')

gh = find_or_create(
    f'/bases/{base_id}/greenhouses', None,
    f'/bases/{base_id}/greenhouses', {'name': '1号温室', 'address': '昆明基地东侧', 'remark': '盆花专用'},
    name_value='1号温室',
)
if not gh:
    print('3. 温室获取/创建失败，退出')
    sys.exit(1)
gh_id = gh['id']
print(f'3. 温室: 1号温室 id={gh_id}')

zone_a = find_or_create(
    f'/greenhouses/{gh_id}/zones', None,
    f'/greenhouses/{gh_id}/zones', {'name': '种植区A', 'zone_type': '种植区', 'area_size': 500, 'remark': '盆花种植区'},
    name_value='种植区A',
)
zone_a_id = zone_a['id'] if zone_a else None
if zone_a:
    print(f'4. 区域A: 种植区A id={zone_a_id}')
else:
    print('4. 区域A获取/创建失败')

zone_b = find_or_create(
    f'/greenhouses/{gh_id}/zones', None,
    f'/greenhouses/{gh_id}/zones', {'name': '暂存区', 'zone_type': '暂存区', 'area_size': 300, 'remark': '入库暂存'},
    name_value='暂存区',
)
zone_b_id = zone_b['id'] if zone_b else None
if zone_b:
    print(f'5. 区域B: 暂存区 id={zone_b_id}')
else:
    print('5. 区域B获取/创建失败')

loc_map = {}
for zone_id in [zone_a_id, zone_b_id]:
    if not zone_id:
        continue
    loc_data = api_get(f'/zones/{zone_id}/locations')
    for l in extract_items(loc_data):
        loc_map[l['code']] = l['id']

loc_defs = [
    (zone_a_id, 'GH1-Z01-001', 'A排1号', 200),
    (zone_a_id, 'GH1-Z01-002', 'A排2号', 200),
    (zone_a_id, 'GH1-Z01-003', 'A排3号', 150),
    (zone_b_id, 'GH1-Z02-001', '暂存1号', 500),
]
for zone_id, code, name, cap in loc_defs:
    if code in loc_map:
        print(f'6. 库位已存在: {code} id={loc_map[code]}')
    elif zone_id:
        result = api_post(f'/zones/{zone_id}/locations', {'code': code, 'name': name, 'capacity': cap})
        if result:
            loc_map[code] = result['id']
            print(f'6. 库位创建成功: {code} id={loc_map[code]}')
        else:
            print(f'6. 库位创建失败: {code}')

var_data = api_get('/flower-varieties', {'page': 1, 'page_size': 100})
var_map = {}
for v in extract_items(var_data):
    var_map[v['name']] = v['id']

var_defs = [
    ('杜鹃-春鹃', '盆花', '粉色', '盆', {'花盆大小': '15cm', '株高': '40-50cm', '冠幅': '30cm'}),
    ('杜鹃-夏鹃', '盆花', '紫色', '盆', {'花盆大小': '15cm', '株高': '35-45cm', '冠幅': '25cm'}),
    ('玫瑰-卡罗拉', '鲜切花', '红色', '扎', {'枝长': '60cm', '花苞直径': '8-10cm', '枝数': '20'}),
    ('蝴蝶兰', '盆花', '白色', '盆', {'花盆大小': '12cm', '株高': '60-70cm', '花箭数': '2-3'}),
]
for name, cat, color, unit, specs in var_defs:
    if name in var_map:
        print(f'7. 品种已存在: {name} id={var_map[name]}')
    else:
        result = api_post('/flower-varieties', {
            'name': name,
            'category': cat,
            'color': color,
            'unit': unit,
            'specifications': json.dumps(specs, ensure_ascii=False),
        })
        if result:
            var_map[name] = result['id']
            print(f'7. 品种创建成功: {name} id={var_map[name]}')
        else:
            print(f'7. 品种创建失败: {name}')

batch_data = api_get('/flower-batches', {'page': 1, 'page_size': 100})
batch_map = {}
for b in extract_items(batch_data):
    batch_map[b['batch_no']] = b['id']

batch_defs = [
    ('杜鹃-春鹃', 'DJ-20260524-001', '昆明花卉', 25.00),
    ('杜鹃-夏鹃', 'DJ-20260524-002', '斗南花卉', 22.00),
    ('玫瑰-卡罗拉', 'MG-20260524-001', '昆明花卉', 15.00),
    ('蝴蝶兰', 'HDL-20260524-001', '广州绿植', 45.00),
]
for var_name, batch_no, supplier, price in batch_defs:
    if batch_no in batch_map:
        print(f'8. 批次已存在: {batch_no} id={batch_map[batch_no]}')
    elif var_name in var_map:
        result = api_post('/flower-batches', {
            'variety_id': var_map[var_name],
            'batch_no': batch_no,
            'supplier': supplier,
            'unit_price': price,
            'production_date': '2026-05-20',
        })
        if result:
            batch_map[batch_no] = result['id']
            print(f'8. 批次创建成功: {batch_no} id={batch_map[batch_no]}')
        else:
            print(f'8. 批次创建失败: {batch_no}')
    else:
        print(f'8. 批次跳过(品种不存在): {batch_no}')

staff_data = api_get('/staff', {'page': 1, 'page_size': 100})
staff_map = {}
for s in extract_items(staff_data):
    staff_map[s['name']] = s['id']

staff_defs = [
    ('张师傅', '13800001111', '种植部'),
    ('李师傅', '13800002222', '种植部'),
    ('王主管', '13800003333', '仓储部'),
]
for name, phone, dept in staff_defs:
    if name in staff_map:
        print(f'9. 员工已存在: {name} id={staff_map[name]}')
    else:
        result = api_post('/staff', {'name': name, 'phone': phone, 'department': dept})
        if result:
            staff_map[name] = result['id']
            print(f'9. 员工创建成功: {name} id={staff_map[name]}')
        else:
            print(f'9. 员工创建失败: {name}')

order1_id = order1_no = None
result = api_post('/inbound-orders', {
    'inbound_type': '采购入库',
    'supplier': '昆明花卉',
    'remark': '5月采购批次-杜鹃',
    'items': [
        {
            'batch_id': batch_map.get('DJ-20260524-001'),
            'location_id': loc_map.get('GH1-Z01-001'),
            'quantity': 80,
            'unit_price': 25.00,
            'staff_id': staff_map.get('张师傅'),
            'handler_name': '张师傅',
            'remark': '春鹃入库',
        },
        {
            'batch_id': batch_map.get('DJ-20260524-002'),
            'location_id': loc_map.get('GH1-Z01-002'),
            'quantity': 50,
            'unit_price': 22.00,
            'staff_id': staff_map.get('李师傅'),
            'handler_name': '李师傅',
            'remark': '夏鹃入库',
        },
    ],
})
if result:
    order1_id = result['id']
    order1_no = result['order_no']
    print(f'10. 入库单1(草稿): {order1_no} id={order1_id}')
else:
    print('10. 入库单1创建失败')

order2_id = order2_no = None
result = api_post('/inbound-orders', {
    'inbound_type': '生产入库',
    'remark': '自产玫瑰入库',
    'items': [
        {
            'batch_id': batch_map.get('MG-20260524-001'),
            'location_id': loc_map.get('GH1-Z01-001'),
            'quantity': 100,
            'unit_price': 15.00,
            'staff_id': staff_map.get('张师傅'),
            'handler_name': '张师傅',
        },
        {
            'batch_id': batch_map.get('MG-20260524-001'),
            'location_id': loc_map.get('GH1-Z01-002'),
            'quantity': 60,
            'unit_price': 15.00,
            'staff_id': staff_map.get('李师傅'),
            'handler_name': '李师傅',
        },
    ],
})
if result:
    order2_id = result['id']
    order2_no = result['order_no']
    print(f'11. 入库单2(草稿): {order2_no} id={order2_id}')
else:
    print('11. 入库单2创建失败')

order3_id = order3_no = None
result = api_post('/inbound-orders', {
    'inbound_type': '采购入库',
    'supplier': '广州绿植',
    'remark': '蝴蝶兰采购入库',
    'items': [
        {
            'batch_id': batch_map.get('HDL-20260524-001'),
            'location_id': loc_map.get('GH1-Z02-001'),
            'quantity': 120,
            'unit_price': 45.00,
            'staff_id': staff_map.get('王主管'),
            'handler_name': '王主管',
        },
    ],
})
if result:
    order3_id = result['id']
    order3_no = result['order_no']
    print(f'12. 入库单3(草稿): {order3_no} id={order3_id}')
else:
    print('12. 入库单3创建失败')

if order2_id:
    r = requests.post(f'{BASE}/inbound-orders/{order2_id}/submit', headers=headers)
    resp = r.json()
    print(f'13. 入库单2提交审核: code={resp.get("code")} msg={resp.get("message")}')

if order3_id:
    r = requests.post(f'{BASE}/inbound-orders/{order3_id}/submit', headers=headers)
    resp = r.json()
    print(f'14. 入库单3提交审核: code={resp.get("code")} msg={resp.get("message")}')

if order2_id:
    r = requests.post(f'{BASE}/inbound-orders/{order2_id}/approve', headers=headers)
    resp = r.json()
    print(f'15. 入库单2审核通过: code={resp.get("code")} msg={resp.get("message")}')

if order3_id:
    r = requests.post(f'{BASE}/inbound-orders/{order3_id}/approve', headers=headers)
    resp = r.json()
    print(f'16. 入库单3审核通过: code={resp.get("code")} msg={resp.get("message")}')

print()
print('=== 测试数据构造完成 ===')
print()
print('入库单状态概览：')
if order1_id:
    print(f'  入库单1 {order1_no}: 草稿（可测试：编辑→提交→审核）')
if order2_id:
    print(f'  入库单2 {order2_no}: 已审核（库存已增加：玫瑰160扎）')
if order3_id:
    print(f'  入库单3 {order3_no}: 已审核（库存已增加：蝴蝶兰120盆）')
print()
print('库存数据：')
print('  GH1-Z01-001: 杜鹃-春鹃 80盆 + 玫瑰-卡罗拉 100扎')
print('  GH1-Z01-002: 杜鹃-夏鹃 50盆 + 玫瑰-卡罗拉 60扎')
print('  GH1-Z02-001: 蝴蝶兰 120盆')
print()
print('测试流程建议：')
print('  1. 在入库管理页找到入库单1（草稿），点击编辑修改明细')
print('  2. 点击提交审核，状态变为待审核')
print('  3. 点击审核通过，状态变为已审核，库存增加')
print('  4. 对已审核单据点击作废，测试库存回退')
