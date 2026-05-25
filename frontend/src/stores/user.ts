import { defineStore } from 'pinia'

export interface UserInfo {
  id: number
  username: string
  real_name: string
  phone: string | null
  role_id: number
  role_name: string
  role_code: string
  is_active: boolean
  must_change_password: boolean
  permissions: string[]
  created_at?: string
}

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    userInfo: null as UserInfo | null,
  }),
  getters: {
    isLoggedIn: (state) => !!state.token,
    hasPermission: (state) => {
      return (code: string) => {
        if (!state.userInfo) return false
        return state.userInfo.permissions.includes(code)
      }
    },
  },
  actions: {
    setToken(token: string) {
      this.token = token
      localStorage.setItem('token', token)
    },
    setUserInfo(info: UserInfo) {
      this.userInfo = info
    },
    logout() {
      this.token = ''
      this.userInfo = null
      localStorage.removeItem('token')
    },
  },
})
