import { createRouter, createWebHashHistory } from 'vue-router'
import { ElMessage } from 'element-plus'

const routes = [
  { path: '/login', component: () => import('../views/Login.vue'), meta: { title: '系统登录' } },
  {
    path: '/',
    component: () => import('../views/Layout.vue'),
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        component: () => import('../views/Dashboard.vue'),
        meta: { title: '工作台' },
      },
      {
        path: 'teachers',
        component: () => import('../views/Teachers.vue'),
        meta: { title: '教师管理', roles: ['admin'] },
      },
      {
        path: 'classes',
        component: () => import('../views/Classes.vue'),
        meta: { title: '班级管理', roles: ['admin'] },
      },
      {
        path: 'classrooms',
        component: () => import('../views/Classrooms.vue'),
        meta: { title: '教室管理', roles: ['admin'] },
      },
      {
        path: 'courses',
        component: () => import('../views/Courses.vue'),
        meta: { title: '课程管理', roles: ['admin'] },
      },
      {
        path: 'semesters',
        component: () => import('../views/Semesters.vue'),
        meta: { title: '学期管理', roles: ['admin'] },
      },
      {
        path: 'global-blackouts',
        component: () => import('../views/GlobalBlackouts.vue'),
        meta: { title: '全局禁排', roles: ['admin'] },
      },
      {
        path: 'week-blackouts',
        component: () => import('../views/WeekBlackouts.vue'),
        meta: { title: '周禁排', roles: ['admin'] },
      },
      {
        path: 'preferences',
        component: () => import('../views/Preferences.vue'),
        meta: { title: '教师偏好', roles: ['admin', 'teacher'] },
      },
      {
        path: 'scheduler',
        component: () => import('../views/Scheduler.vue'),
        meta: { title: '自动排课', roles: ['admin'] },
      },
      {
        path: 'timetable',
        component: () => import('../views/Timetable.vue'),
        meta: { title: '课表查询与微调' },
      },
      {
        path: 'plans',
        component: () => import('../views/Plans.vue'),
        meta: { title: '方案管理', roles: ['admin'] },
      },
      {
        path: 'reports',
        component: () => import('../views/Reports.vue'),
        meta: { title: '统计报表' },
      },
      {
        path: 'users',
        component: () => import('../views/Users.vue'),
        meta: { title: '用户与权限管理', roles: ['admin'] },
      },
    ],
  },
]

const router = createRouter({ history: createWebHashHistory(), routes })

router.beforeEach((to) => {
  const token = localStorage.getItem('token')
  const user = JSON.parse(localStorage.getItem('user') || '{}')

  if (to.path !== '/login' && !token) return '/login'
  if (to.path === '/login' && token) return '/'

  // RBAC 路由权限守卫
  if (to.meta.roles && user.role) {
    if (!to.meta.roles.includes(user.role) && user.role !== 'admin') {
      ElMessage.warning(`无权限访问「${to.meta.title || to.path}」`)
      return '/timetable'
    }
  }

  return true
})

export default router
