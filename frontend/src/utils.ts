import { RouteLocationNormalizedLoaded } from 'vue-router'

import { handlePromiseError } from 'src/stores'
import { useAuthStore } from 'src/stores/auth'
import { useUserStore } from 'src/stores/user'
import { TimeOffRequestDates } from 'src/types'

const authStore = useAuthStore()
const userStore = useUserStore()

export function getRouteParam(
  route: RouteLocationNormalizedLoaded, param: string
): string | null {
  if (!route || route.params[param] == undefined) {
    return null
  } else {
    return typeof route.params[param] == 'string' ? route.params[param] :
      route.params[param][0]
  }
}

export function getRoutePk(route: RouteLocationNormalizedLoaded) {
  return getRouteParam(route, 'pk')
}

export function getRouteQuery(
  route: RouteLocationNormalizedLoaded, query: string
): string | null {
  if (!route || route.query[query] == undefined) {
    return null
  } else {
    return route.query[query] as string
  }
}

export function getCurrentUser(): Promise<any> {
  // Get the current user from the store. If the user is not authenticated,
  // reject the promise.
  return new Promise((resolve, reject) => {
    if (!authStore.isAuthenticated) {
      reject('User is not authenticated')
    } else if (userStore.isProfileLoaded) {
      resolve(userStore.getEmployeeProfile)
    } else {
      userStore.userRequest()
        .then(() => {
          resolve(userStore.getEmployeeProfile)
        })
        .catch(e => {
          handlePromiseError(reject, 'Error getting user from store', e)
        })
    }
  })
}

export function isInteger(str: string): boolean {
  return /^\+?(0|[1-9]\d*)$/.test(str);
}


export function totalHours(
  dates: TimeOffRequestDates, startTime: string, endTime: string
): number {
  // Calculate the total hours requested from the start date/time and end
  // date/time. Only count work hours between 08:00 and 17:00 and not between
  // 12:00 and 13:00. Only count weekdays.
  if (dates == null) {
    return 0
  }
  if (
    typeof dates != 'string' && (!dates.from || !dates.to)
  ) {
    return 0
  }
  let date1, date2
  if (typeof dates == 'string') {
    date1 = dates.replace(/\//g, '-')
    date2 = dates.replace(/\//g, '-')
  } else {
    date1 = dates.from.replace(/\//g, '-')
    date2 = dates.to.replace(/\//g, '-')
  }
  const time1 = startTime ? startTime : '08:00'
  const time2 = endTime ? endTime : '17:00'
  const start = new Date(`${date1}T${time1}`)
  const end = new Date(`${date2}T${time2}`)
  const workStartHour = 8
  const workGapStartHour = 12
  const workGapEndHour = 13
  const workEndHour = 17
  let total = 0
  const current = new Date(start)
  let isWeekday = current.getDay() !== 0 && current.getDay() !== 6
  while (current < end) {
    const hour = current.getHours()
    isWeekday = current.getDay() !== 0 && current.getDay() !== 6
    if (
      isWeekday && hour >= workStartHour && hour < workEndHour &&
      (hour < workGapStartHour || hour >= workGapEndHour)
    ) {
      total += 1
    }
    current.setHours(current.getHours() + 1)
  }
  return total
}
