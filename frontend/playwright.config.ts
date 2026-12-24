/** Configuration de vérification visuelle et fonctionnelle. */
import {defineConfig} from '@playwright/test'

export default defineConfig({
  testDir:'./tests/e2e',
  timeout:75000,
  fullyParallel:false,
  use:{baseURL:process.env.DOCUFLOW_WEB_URL??'http://localhost:5173',channel:process.env.DOCUFLOW_BROWSER||undefined,
    screenshot:'only-on-failure',trace:'retain-on-failure'},
})
