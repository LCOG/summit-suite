import { Configuration, UserAgentApplication } from 'msal'

// For msal.js Azure/AD SSO
const msalConfig: Configuration = {
  auth: {
    clientId: '2c4ec8a0-6be9-4c9c-a6b6-6a40392b8e3e',
    authority:
      'https://login.microsoftonline.com/9a80ddb7-1790-4782-a634-ef32f273169c',
    redirectUri: process.env.DASHBOARD_URL,
  },
  cache: {
    cacheLocation: 'sessionStorage', // Configures where cache will be stored
    storeAuthStateInCookie: false, // Set to true if having issues on IE11/Edge
  }
}

export const myMSALObj = new UserAgentApplication(msalConfig)
