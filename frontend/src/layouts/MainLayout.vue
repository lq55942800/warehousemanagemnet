<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import {
  Odometer,
  OfficeBuilding,
  House,
  Cherry,
  Bottom,
  Top,
  Search,
  User,
  Setting,
  ArrowLeft,
  ArrowRight,
  SwitchButton,
  Stamp,
} from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { logout as logoutApi } from '@/api/auth'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const isCollapse = ref(false)

const sideWidth = computed(() => (isCollapse.value ? '64px' : '220px'))

// 菜单项配置
const menuItems = [
  { index: '/dashboard', title: '仪表盘', icon: Odometer },
  { index: '/bases', title: '基地管理', icon: OfficeBuilding },
  { index: '/greenhouses', title: '温室管理', icon: House },
  { index: '/flowers', title: '花卉品种', icon: Cherry },
  { index: '/inbound', title: '入库管理', icon: Bottom },
  { index: '/outbound', title: '出库管理', icon: Top },
  { index: '/inventory', title: '库存查询', icon: Search },
  { index: '/staff', title: '员工管理', icon: User },
  {
    index: '/system',
    title: '系统设置',
    icon: Setting,
    children: [
      { index: '/users', title: '用户管理' },
      { index: '/roles', title: '角色权限' },
      { index: '/logs', title: '操作日志' },
      { index: '/approval', title: '审批链管理', icon: Stamp },
    ],
  },
]

// 面包屑
const breadcrumbs = computed(() => {
  const matched = route.matched.filter((item) => item.meta?.title)
  return matched
})

// 当前激活的菜单
const activeMenu = computed(() => route.path)

// 退出登录
const handleLogout = async () => {
  try {
    await logoutApi()
  } catch {
    // 即使接口报错也继续清除本地状态
  }
  userStore.logout()
  router.push('/login')
}
</script>

<template>
  <el-container class="main-layout">
    <!-- 侧边栏 -->
    <el-aside :width="sideWidth" class="aside">
      <div class="logo">
        <span v-show="!isCollapse" class="logo-text">花卉温室管理</span>
        <span v-show="isCollapse" class="logo-text-short">花卉</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        :collapse="isCollapse"
        :collapse-transition="false"
        router
        background-color="#304156"
        text-color="#bfcbd9"
        active-text-color="#409eff"
        class="side-menu"
      >
        <template v-for="item in menuItems" :key="item.index">
          <!-- 有子菜单 -->
          <el-sub-menu v-if="item.children" :index="item.index">
            <template #title>
              <el-icon><component :is="item.icon" /></el-icon>
              <span>{{ item.title }}</span>
            </template>
            <el-menu-item
              v-for="child in item.children"
              :key="child.index"
              :index="child.index"
            >
              <span>{{ child.title }}</span>
            </el-menu-item>
          </el-sub-menu>
          <!-- 无子菜单 -->
          <el-menu-item v-else :index="item.index">
            <el-icon><component :is="item.icon" /></el-icon>
            <template #title>{{ item.title }}</template>
          </el-menu-item>
        </template>
      </el-menu>
    </el-aside>

    <el-container>
      <!-- 顶栏 -->
      <el-header class="header">
        <div class="header-left">
          <el-icon
            class="collapse-btn"
            @click="isCollapse = !isCollapse"
          >
            <component :is="isCollapse ? ArrowRight : ArrowLeft" />
          </el-icon>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/dashboard' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item v-for="item in breadcrumbs" :key="item.path">
              {{ item.meta.title }}
            </el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-right">
          <el-dropdown @command="handleLogout">
            <span class="user-info">
              <el-avatar :size="32" icon="UserFilled" />
              <span class="username">{{ userStore.userInfo?.username || '管理员' }}</span>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="logout" :icon="SwitchButton">
                  退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <!-- 内容区 -->
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped lang="scss">
.main-layout {
  height: 100vh;
}

.aside {
  background-color: #304156;
  transition: width 0.3s;
  overflow: hidden;
}

.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #263445;
  color: #fff;
  font-size: 16px;
  font-weight: bold;
  white-space: nowrap;
  overflow: hidden;
}

.logo-text {
  font-size: 16px;
}

.logo-text-short {
  font-size: 14px;
}

.side-menu {
  border-right: none;
  height: calc(100vh - 60px);
  overflow-y: auto;

  &:not(.el-menu--collapse) {
    width: 220px;
  }
}

.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background-color: #fff;
  border-bottom: 1px solid #e6e6e6;
  padding: 0 20px;
  height: 60px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.collapse-btn {
  font-size: 20px;
  cursor: pointer;
  color: #606266;

  &:hover {
    color: #409eff;
  }
}

.header-right {
  display: flex;
  align-items: center;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  color: #606266;

  &:hover {
    color: #409eff;
  }
}

.username {
  font-size: 14px;
}

.main-content {
  background-color: #f0f2f5;
  padding: 20px;
  overflow-y: auto;
}
</style>
