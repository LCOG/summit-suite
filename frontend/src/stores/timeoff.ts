import axios from 'axios'
import { defineStore } from 'pinia'

import { apiURL, handlePromiseError } from 'src/stores/index'
import { useAuthStore } from 'src/stores/auth'
import { useUserStore } from 'src/stores/user'
import {
  EmployeeConflictingResponsibilities, RequestType, TimeOffRequestAcknowledge,
  TimeOffRequestCreate, TimeOffRequestDates, TimeOffRequestRetrieve,
  TimeOffRequestUpdate
} from 'src/types'
import { myMSALObj } from 'src/utils/ms-auth'


export const useTimeOffStore = defineStore('timeoff', {
  state: () => ({
    myTimeOffRequests: [] as Array<TimeOffRequestRetrieve>,
    requestTypes: [] as Array<RequestType>,
    currentTimeOffRequest: {} as TimeOffRequestRetrieve,
    teamTimeOffRequests: [] as Array<TimeOffRequestRetrieve>,
    calendar: {timeoff: [] as Array<TimeOffRequestRetrieve>},
    managedTimeOffRequests: [] as Array<TimeOffRequestRetrieve>,
    conflictingResponsibilities:
      [] as Array<EmployeeConflictingResponsibilities>
  }),

  getters: {},

  actions: {
    getMyTimeOffRequests() {
      return new Promise((resolve, reject) => {
        axios({ url: `${ apiURL }api/v1/timeoffrequest` })
          .then(resp => {
            this.myTimeOffRequests = resp.data.results
            resolve('Successfully got my time off requests')
          })
          .catch(e => {
            handlePromiseError(reject, 'Error getting my time off requests', e)
          })
      })
    },
    getTeamTimeOffRequests(monday: Date | null = null) {
      return new Promise((resolve, reject) => {
        let dateParam = ''
        if (monday) {
          const mondayDate = monday.toISOString().split('T')[0]
          // Add four days to get Friday
          const fridayDate = new Date(monday.getTime() + 4*86400000)
            .toISOString().split('T')[0]
          dateParam = `&start=${ mondayDate }&end=${ fridayDate }`
        } else {
          const today = new Date()
          const oneYearAgo = new Date(
            today.getFullYear() - 1, today.getMonth(), today.getDate()
          )
          const startParam = oneYearAgo.toISOString().split('T')[0]
          const oneYearFromNow = new Date(
            today.getFullYear() + 1, today.getMonth(), today.getDate()
          )
          const endParam = oneYearFromNow.toISOString().split('T')[0]
          dateParam = `&start=${ startParam }&end=${ endParam }`
        }
        const authStore = useAuthStore()
        authStore.getMSGraphToken(myMSALObj)
          // Pass graph token so we can get team calendar events
          .then(({token, expiresOn}) => {
            axios({
              url: `${ apiURL }api/v1/timeoffrequest?team=True${ dateParam }`,
              headers: {
                'X-Microsoft-Graph-Token': `${token}`,
                'X-Microsoft-Graph-Expires-On': `${expiresOn}`
              }
            })
              .then(resp => {
                this.teamTimeOffRequests = resp.data.results
                resolve('Successfully got team time off requests')
              })
              .catch(e => {
                handlePromiseError(
                  reject, 'Error getting team time off requests', e
                )
              })
          })
      })
    },
    getCalendar({monday, unit, manager, title}: {
      monday: Date | null, unit: number, manager: number, title: number
    }) {
      return new Promise((resolve, reject) => {
        let params = ''
        if (monday) {
          const mondayDate = monday.toISOString().split('T')[0]
          const fridayDate = new Date(monday.getTime() + 4*86400000)
            .toISOString().split('T')[0]
          params = `?start=${ mondayDate }&end=${ fridayDate }`
        } else {
          const today = new Date()
          const oneYearAgo = new Date(
            today.getFullYear() - 1, today.getMonth(), today.getDate()
          )
          const startParam = oneYearAgo.toISOString().split('T')[0]
          const oneYearFromNow = new Date(
            today.getFullYear() + 1, today.getMonth(), today.getDate()
          )
          const endParam = oneYearFromNow.toISOString().split('T')[0]
          params = `?start=${ startParam }&end=${ endParam }`
        }
        if (unit !== -1) {
          params += `&unit=${ unit }`
        }
        if (manager !== -1) {
          params += `&manager=${ manager }`
        }
        if (title !== -1) {
          params += `&title=${ title }`
        }

        axios({ url: `${ apiURL }api/v1/calendar${ params }` })
          .then(resp => {
            this.calendar = resp.data
            resolve('Successfully got calendar')
          })
          .catch(e => {
            handlePromiseError(reject, 'Error getting calendar', e)
          })
      })
    },
    getManagedTimeOffRequests() {
      return new Promise((resolve, reject) => {
        axios({ url: `${ apiURL }api/v1/timeoffrequest?managed=True` })
          .then(resp => {
            this.managedTimeOffRequests = resp.data.results
            resolve('Successfully got managed time off requests')
          })
          .catch(e => {
            handlePromiseError(
              reject, 'Error getting managed time off requests', e
            )
          })
      })
    },
    getConflictingResponsibilites(data: { dates: TimeOffRequestDates}) {
      return new Promise((resolve, reject) => {
        axios({
          url: `${ apiURL }api/v1/timeoffrequest/conflicting_responsibilities`,
          data: data,
          method: 'POST'
        })
          .then(resp => {
            this.conflictingResponsibilities = resp.data
            resolve('Successfully got conflicting responsibilities')
          })
          .catch(e => {
            handlePromiseError(
              reject, 'Error getting conflicting responsibilities', e
            )
          })
      })
    },
    getCurrentTimeOffRequest(pk: string) {
      return new Promise((resolve, reject) => {
        axios({ url: `${ apiURL }api/v1/timeoffrequest/${ pk }` })
          .then(resp => {
            this.currentTimeOffRequest = resp.data
            resolve('Successfully got current time off request')
          })
          .catch(e => {
            handlePromiseError(
              reject, 'Error getting current time off request', e
            )
          })
      })
    },
    getRequestTypes(): Promise<RequestType[]> {
      return new Promise((resolve, reject) => {
        axios({ url: `${ apiURL }api/v1/requesttype` })
          .then(resp => {
            this.requestTypes = resp.data.results
            resolve(resp.data.results)
          })
          .catch(e => {
            handlePromiseError(reject, 'Error getting request types', e)
          })
      })
    },
    createTimeOffRequest(timeOffRequest: TimeOffRequestCreate) {
      return new Promise((resolve, reject) => {
        const authStore = useAuthStore()
        authStore.getMSGraphToken(myMSALObj)
          .then(({token, expiresOn}) => {
            axios({
              url: `${ apiURL }api/v1/timeoffrequest`,
              data: timeOffRequest,
              method: 'POST',
              headers: {
                'X-Microsoft-Graph-Token': `${token}`,
                'X-Microsoft-Graph-Expires-On': `${expiresOn}`
              }
            })
              .then(() => {
                this.getMyTimeOffRequests()
                const userStore = useUserStore()
                userStore.userRequest()
                  .catch(err => console.log(err))
                resolve('Successfully created time off request')
              })
              .catch(e => {
                handlePromiseError(reject, 'Error creating time off request', e)
              })
          })
          .catch(e => {
            handlePromiseError(reject, 'Error getting MS Graph token', e)
          })
      })
    },
    updateTimeOffRequest(data: TimeOffRequestUpdate) {
      return new Promise((resolve, reject) => {
        const authStore = useAuthStore()
        authStore.getMSGraphToken(myMSALObj)
          .then(({token, expiresOn}) => {
            axios({
              url: `${ apiURL }api/v1/timeoffrequest/${ data.pk }`,
              data,
              method: 'PUT',
              headers: {
                'X-Microsoft-Graph-Token': `${token}`,
                'X-Microsoft-Graph-Expires-On': `${expiresOn}`
              }
            })
              .then(() => {
                this.getMyTimeOffRequests()
                const userStore = useUserStore()
                userStore.userRequest()
                  .catch(err => console.log(err))
                resolve('Successfully updated time off request')
              })
              .catch(e => {
                handlePromiseError(reject, 'Error updating time off request', e)
              })
          })
          .catch(e => {
            handlePromiseError(reject, 'Error getting MS Graph token', e)
          })
      })
    },
    approveTimeOffRequest(data: TimeOffRequestAcknowledge) {
      return new Promise((resolve, reject) => {
        axios({
          url: `${ apiURL }api/v1/timeoffrequest/${ data.pk }`,
          data,
          method: 'PATCH'
        })
          .then(() => {
            this.getMyTimeOffRequests()
            resolve('Successfully approved time off request')
          })
          .catch(e => {
            handlePromiseError(
              reject, 'Error approving time off request', e
            )
          })
      })
    },
    deleteTimeOffRequest(pk: string) {
      return new Promise((resolve, reject) => {
        const authStore = useAuthStore()
        authStore.getMSGraphToken(myMSALObj)
          .then(({token, expiresOn}) => {
            axios({
              url: `${ apiURL }api/v1/timeoffrequest/${ pk }`,
              method: 'DELETE',
              headers: {
                'X-Microsoft-Graph-Token': `${token}`,
                'X-Microsoft-Graph-Expires-On': `${expiresOn}`
              }
            })
              .then(() => {
                this.getMyTimeOffRequests()
                resolve('Successfully deleted time off request')
              })
              .catch(e => {
                handlePromiseError(reject, 'Error deleting time off request', e)
              })
          })
          .catch(e => {
            handlePromiseError(reject, 'Error getting MS Graph token', e)
          })
      })
    },
    authLogout() {
      return new Promise((resolve) => {
        this.$reset()
        resolve('Successfully triggered logout')
      })
    }
  }
})
