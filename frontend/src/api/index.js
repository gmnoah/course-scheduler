import http from './http'

// 认证与用户权限
export const login = (data) => http.post('/auth/login', data)
export const listUsers = () => http.get('/auth/users')
export const createUser = (data) => http.post('/auth/users', data)
export const updateUser = (id, data) => http.put(`/auth/users/${id}`, data)
export const deleteUser = (id) => http.delete(`/auth/users/${id}`)
export const listRoles = () => http.get('/auth/roles')
export const changePassword = (data) => http.post('/auth/change-password', data)

// 学期
export const listSemesters = () => http.get('/semesters')
export const getSemester = (id) => http.get(`/semesters/${id}`)
export const createSemester = (data) => http.post('/semesters', data)
export const updateSemester = (id, data) => http.put(`/semesters/${id}`, data)
export const deleteSemester = (id) => http.delete(`/semesters/${id}`)

// 教师
export const listTeachers = () => http.get('/teachers')
export const createTeacher = (data) => http.post('/teachers', data)
export const updateTeacher = (id, data) => http.put(`/teachers/${id}`, data)
export const deleteTeacher = (id) => http.delete(`/teachers/${id}`)

// 班级
export const listClasses = () => http.get('/classes')
export const createClass = (data) => http.post('/classes', data)
export const updateClass = (id, data) => http.put(`/classes/${id}`, data)
export const deleteClass = (id) => http.delete(`/classes/${id}`)

// 教室
export const listClassrooms = () => http.get('/classrooms')
export const createClassroom = (data) => http.post('/classrooms', data)
export const updateClassroom = (id, data) => http.put(`/classrooms/${id}`, data)
export const deleteClassroom = (id) => http.delete(`/classrooms/${id}`)

// 课程
export const listCourses = (semesterId) =>
  http.get('/courses', { params: semesterId ? { semester_id: semesterId } : {} })
export const createCourse = (data) => http.post('/courses', data)
export const updateCourse = (id, data) => http.put(`/courses/${id}`, data)
export const deleteCourse = (id) => http.delete(`/courses/${id}`)

// 规则
export const listGlobalBlackouts = (semesterId) =>
  http.get('/rules/global-blackouts', { params: semesterId ? { semester_id: semesterId } : {} })
export const createGlobalBlackout = (data) => http.post('/rules/global-blackouts', data)
export const updateGlobalBlackout = (id, data) => http.put(`/rules/global-blackouts/${id}`, data)
export const deleteGlobalBlackout = (id) => http.delete(`/rules/global-blackouts/${id}`)

export const listWeekBlackouts = (semesterId) =>
  http.get('/rules/week-blackouts', { params: semesterId ? { semester_id: semesterId } : {} })
export const createWeekBlackout = (data) => http.post('/rules/week-blackouts', data)
export const updateWeekBlackout = (id, data) => http.put(`/rules/week-blackouts/${id}`, data)
export const deleteWeekBlackout = (id) => http.delete(`/rules/week-blackouts/${id}`)

export const listPreferences = (teacherId, semesterId) =>
  http.get('/rules/preferences', { params: { teacher_id: teacherId, semester_id: semesterId } })
export const batchCreatePreferences = (data) => http.post('/rules/preferences/batch', data)
export const deletePreference = (id) => http.delete(`/rules/preferences/${id}`)

// 排课
export const runScheduler = (data) => http.post('/scheduler/run', data)
export const listPlans = (semesterId) =>
  http.get('/plans', { params: semesterId ? { semester_id: semesterId } : {} })
export const publishPlan = (id) => http.post(`/plans/${id}/publish`)
export const deletePlan = (id) => http.delete(`/plans/${id}`)

// 课表
export const getTimetable = (params) => http.get('/timetable', { params })
export const getCurrentTimetable = (semesterId) =>
  http.get('/timetable/current', { params: semesterId ? { semester_id: semesterId } : {} })

// 冲突检测与统计
export const checkConflicts = (planId) => http.post('/conflicts/check', { plan_id: planId })
export const getStats = (semesterId) =>
  http.get('/stats/summary', { params: semesterId ? { semester_id: semesterId } : {} })

// 人工调整与拖拽微调
export const manualAdjust = (data) => http.post('/timetable/adjust', data)
export const adjustScheduleItem = (data) => http.post('/timetable/item-adjust', data)
export const swapScheduleItems = (data) => http.post('/timetable/swap', data)
export const getValidSlots = (data) => http.post('/timetable/valid-slots', data)

// Excel 导入与模板下载
export const importExcel = (kind, file, semesterId) => {
  const form = new FormData()
  form.append('file', file)
  return http.post(`/io/import/${kind}`, form, {
    params: semesterId ? { semester_id: semesterId } : {},
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}
