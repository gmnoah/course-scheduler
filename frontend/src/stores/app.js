import { defineStore } from 'pinia'

export const useAppStore = defineStore('app', {
  state: () => ({
    user: JSON.parse(localStorage.getItem('user') || 'null'),
    currentSemesterId: Number(localStorage.getItem('semesterId') || 0),
    isDark: localStorage.getItem('theme') === 'dark',
  }),
  actions: {
    setUser(user) {
      this.user = user
      localStorage.setItem('user', JSON.stringify(user))
    },
    logout() {
      this.user = null
      localStorage.removeItem('user')
      localStorage.removeItem('token')
    },
    setSemester(id) {
      this.currentSemesterId = id
      localStorage.setItem('semesterId', String(id || 0))
    },
    initTheme() {
      if (this.isDark) {
        document.documentElement.classList.add('dark')
      } else {
        document.documentElement.classList.remove('dark')
      }
    },
    toggleTheme() {
      this.isDark = !this.isDark
      localStorage.setItem('theme', this.isDark ? 'dark' : 'light')
      this.initTheme()
    },
  },
})
