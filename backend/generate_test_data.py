import requests
import random
import time
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000/api/v1"

class TestDataGenerator:
    def __init__(self):
        self.token = None
        self.session = requests.Session()
        self.bases = []
        self.greenhouses = []
        self.zones = []
        self.locations = []
        self.varieties = []
        self.batches = []
        self.staffs = []
        self.timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        
    def login(self):
        print("正在登录...")
        response = self.session.post(f"{BASE_URL}/auth/login", json={
            "username": "admin",
            "password": "admin123"
        })
        if response.status_code == 200:
            data = response.json()
            self.token = data["data"]["access_token"]
            self.session.headers.update({"Authorization": f"Bearer {self.token}"})
            print("登录成功!")
            return True
        else:
            print(f"登录失败: {response.text}")
            return False
    
    def create_bases(self, count=100):
        print(f"\n正在创建 {count} 个基地...")
        created = 0
        for i in range(1, count + 1):
            try:
                response = self.session.post(f"{BASE_URL}/bases", json={
                    "name": f"基地{self.timestamp}{i:03d}",
                    "address": f"地址{i}号",
                    "status": "启用",
                    "remark": f"备注{i}"
                })
                if response.status_code == 200:
                    result = response.json()
                    if result.get("code") == 0:
                        base_data = result["data"]
                        self.bases.append(base_data)
                        created += 1
                        if created % 10 == 0:
                            print(f"  已创建 {created}/{count} 个")
            except Exception as e:
                pass
        print(f"基地创建完成，共创建 {created} 个")
        return created
    
    def create_greenhouses(self, count=100):
        print(f"\n正在创建 {count} 个温室...")
        created = 0
        for i in range(1, count + 1):
            try:
                base = random.choice(self.bases)
                response = self.session.post(f"{BASE_URL}/bases/{base['id']}/greenhouses", json={
                    "name": f"温室{self.timestamp}{i:03d}",
                    "address": f"地址{i}",
                    "status": "启用",
                    "remark": f"备注{i}"
                })
                if response.status_code == 200:
                    result = response.json()
                    if result.get("code") == 0:
                        gh_data = result["data"]
                        self.greenhouses.append(gh_data)
                        created += 1
                        if created % 10 == 0:
                            print(f"  已创建 {created}/{count} 个")
            except Exception as e:
                pass
        print(f"温室创建完成，共创建 {created} 个")
        return created
    
    def create_zones(self, count=100):
        print(f"\n正在创建 {count} 个区域...")
        created = 0
        zone_types = ["种植区", "育苗区", "储存区", "展示区"]
        for i in range(1, count + 1):
            try:
                greenhouse = random.choice(self.greenhouses)
                response = self.session.post(f"{BASE_URL}/greenhouses/{greenhouse['id']}/zones", json={
                    "name": f"区域{self.timestamp}{i:03d}",
                    "zone_type": random.choice(zone_types),
                    "area_size": round(random.uniform(100, 1000), 2),
                    "remark": f"备注{i}"
                })
                if response.status_code == 200:
                    result = response.json()
                    if result.get("code") == 0:
                        zone_data = result["data"]
                        self.zones.append(zone_data)
                        created += 1
                        if created % 10 == 0:
                            print(f"  已创建 {created}/{count} 个")
            except Exception as e:
                pass
        print(f"区域创建完成，共创建 {created} 个")
        return created
    
    def create_locations(self, count=100):
        print(f"\n正在创建 {count} 个库位...")
        created = 0
        for i in range(1, count + 1):
            try:
                zone = random.choice(self.zones)
                response = self.session.post(f"{BASE_URL}/zones/{zone['id']}/locations", json={
                    "code": f"LOC{self.timestamp}{i:04d}",
                    "name": f"库位{i:03d}",
                    "capacity": random.randint(100, 1000),
                    "remark": f"备注{i}"
                })
                if response.status_code == 200:
                    result = response.json()
                    if result.get("code") == 0:
                        loc_data = result["data"]
                        self.locations.append(loc_data)
                        created += 1
                        if created % 10 == 0:
                            print(f"  已创建 {created}/{count} 个")
            except Exception as e:
                pass
        print(f"库位创建完成，共创建 {created} 个")
        return created
    
    def create_flower_varieties(self, count=100):
        print(f"\n正在创建 {count} 个花卉品种...")
        categories = ["观叶植物", "观花植物", "多肉植物", "水培植物", "盆栽植物"]
        colors = ["红色", "粉色", "白色", "黄色", "紫色", "蓝色", "绿色", "橙色"]
        units = ["盆", "株", "棵", "支"]
        
        created = 0
        for i in range(1, count + 1):
            try:
                response = self.session.post(f"{BASE_URL}/flower-varieties", json={
                    "name": f"品种{self.timestamp}{i:03d}",
                    "category": random.choice(categories),
                    "color": random.choice(colors),
                    "specifications": f"规格{i}",
                    "unit": random.choice(units),
                    "remark": f"备注{i}"
                })
                if response.status_code == 200:
                    result = response.json()
                    if result.get("code") == 0:
                        variety_data = result["data"]
                        self.varieties.append(variety_data)
                        created += 1
                        if created % 10 == 0:
                            print(f"  已创建 {created}/{count} 个")
            except Exception as e:
                pass
        print(f"品种创建完成，共创建 {created} 个")
        return created
    
    def create_flower_batches(self, count=100):
        print(f"\n正在创建 {count} 个花卉批次...")
        created = 0
        suppliers = ["供应商A", "供应商B", "供应商C", "供应商D", "供应商E"]
        base_date = datetime.now() - timedelta(days=365)
        
        for i in range(1, count + 1):
            try:
                variety = random.choice(self.varieties)
                production_date = (base_date + timedelta(days=random.randint(0, 365))).strftime("%Y-%m-%d")
                
                response = self.session.post(f"{BASE_URL}/flower-batches", json={
                    "variety_id": variety["id"],
                    "batch_no": f"B{self.timestamp}{i:04d}",
                    "supplier": random.choice(suppliers),
                    "production_date": production_date,
                    "quantity": random.randint(0, 100),
                    "unit_price": round(random.uniform(10, 500), 2),
                    "status": "活跃",
                    "remark": f"备注{i}"
                })
                if response.status_code == 200:
                    result = response.json()
                    if result.get("code") == 0:
                        batch_data = result["data"]
                        self.batches.append(batch_data)
                        created += 1
                        if created % 10 == 0:
                            print(f"  已创建 {created}/{count} 个")
            except Exception as e:
                pass
        print(f"批次创建完成，共创建 {created} 个")
        return created
    
    def create_staffs(self, count=100):
        print(f"\n正在创建 {count} 个员工...")
        departments = ["生产部", "销售部", "仓储部", "质检部", "管理部"]
        statuses = ["在职", "离职"]
        
        created = 0
        for i in range(1, count + 1):
            try:
                response = self.session.post(f"{BASE_URL}/staff", json={
                    "name": f"员工{self.timestamp}{i:03d}",
                    "phone": f"138{random.randint(10000000, 99999999)}",
                    "department": random.choice(departments),
                    "status": random.choice(statuses),
                    "remark": f"备注{i}"
                })
                if response.status_code == 200:
                    result = response.json()
                    if result.get("code") == 0:
                        staff_data = result["data"]
                        self.staffs.append(staff_data)
                        created += 1
                        if created % 10 == 0:
                            print(f"  已创建 {created}/{count} 个")
            except Exception as e:
                pass
        print(f"员工创建完成，共创建 {created} 个")
        return created
    
    def create_inbound_orders(self, count=100):
        print(f"\n正在创建 {count} 个入库单...")
        created = 0
        inbound_types = ["采购入库", "生产入库"]
        suppliers = ["供应商A", "供应商B", "供应商C"]
        
        for i in range(1, count + 1):
            try:
                inbound_type = random.choice(inbound_types)
                items_count = random.randint(1, 5)
                items = []
                
                for _ in range(items_count):
                    batch = random.choice(self.batches)
                    location = random.choice(self.locations)
                    staff = random.choice(self.staffs) if self.staffs else None
                    
                    items.append({
                        "batch_id": batch["id"],
                        "location_id": location["id"],
                        "quantity": random.randint(10, 100),
                        "unit_price": round(random.uniform(10, 200), 2),
                        "staff_id": staff["id"] if staff else None,
                        "handler_name": staff["name"] if staff else f"经办人{random.randint(1, 100)}",
                        "remark": f"明细{random.randint(1, 1000)}"
                    })
                
                response = self.session.post(f"{BASE_URL}/inbound-orders", json={
                    "inbound_type": inbound_type,
                    "supplier": random.choice(suppliers) if inbound_type == "采购入库" else None,
                    "remark": f"备注{i}",
                    "items": items
                })
                if response.status_code == 200:
                    result = response.json()
                    if result.get("code") == 0:
                        created += 1
                        if created % 10 == 0:
                            print(f"  已创建 {created}/{count} 个")
            except Exception as e:
                pass
        print(f"入库单创建完成，共创建 {created} 个")
        return created
    
    def create_outbound_orders(self, count=100):
        print(f"\n正在创建 {count} 个出库单...")
        created = 0
        outbound_types = ["销售出库", "其他出库"]
        customers = ["客户A", "客户B", "客户C", "客户D"]
        
        for i in range(1, count + 1):
            try:
                outbound_type = random.choice(outbound_types)
                items_count = random.randint(1, 3)
                items = []
                
                for _ in range(items_count):
                    batch = random.choice(self.batches)
                    location = random.choice(self.locations)
                    staff = random.choice(self.staffs) if self.staffs else None
                    
                    items.append({
                        "batch_id": batch["id"],
                        "location_id": location["id"],
                        "quantity": random.randint(1, 20),
                        "unit_price": round(random.uniform(10, 200), 2),
                        "staff_id": staff["id"] if staff else None,
                        "handler_name": staff["name"] if staff else f"经办人{random.randint(1, 100)}",
                        "remark": f"明细{random.randint(1, 1000)}"
                    })
                
                response = self.session.post(f"{BASE_URL}/outbound-orders", json={
                    "outbound_type": outbound_type,
                    "customer": random.choice(customers) if outbound_type == "销售出库" else None,
                    "remark": f"备注{i}",
                    "items": items
                })
                if response.status_code == 200:
                    result = response.json()
                    if result.get("code") == 0:
                        created += 1
                        if created % 10 == 0:
                            print(f"  已创建 {created}/{count} 个")
            except Exception as e:
                pass
        print(f"出库单创建完成，共创建 {created} 个")
        return created
    
    def generate_all(self):
        print("=" * 60)
        print("开始生成测试数据")
        print("=" * 60)
        
        if not self.login():
            return
        
        start_time = time.time()
        
        self.create_bases(100)
        self.create_greenhouses(100)
        self.create_zones(100)
        self.create_locations(100)
        self.create_flower_varieties(100)
        self.create_flower_batches(100)
        self.create_staffs(100)
        self.create_inbound_orders(100)
        self.create_outbound_orders(100)
        
        end_time = time.time()
        
        print("\n" + "=" * 60)
        print(f"测试数据生成完成！")
        print(f"总耗时: {end_time - start_time:.2f} 秒")
        print("=" * 60)

if __name__ == "__main__":
    generator = TestDataGenerator()
    generator.generate_all()
