/** Parcours réel d'import et de revue, avec captures à deux largeurs. */
import {expect,test} from '@playwright/test'
import {resolve} from 'node:path'
import {readFile} from 'node:fs/promises'

test('importe un lot, vérifie la preuve et approuve', async({page},info)=>{
  test.skip(!process.env.DOCUFLOW_TEST_PASSWORD,'Renseigner le mot de passe du compte de vérification')
  await page.goto('/')
  await page.getByLabel('Identifiant').fill(process.env.DOCUFLOW_TEST_USERNAME??'admin')
  await page.getByLabel('Mot de passe').fill(process.env.DOCUFLOW_TEST_PASSWORD!)
  await page.getByRole('button',{name:'Se connecter'}).click()
  await expect(page.getByRole('heading',{name:'Vue d’ensemble'})).toBeVisible()
  await page.screenshot({path:info.outputPath('overview-desktop.png'),fullPage:true})
  await page.getByRole('button',{name:'Importer des documents'}).click()
  const dialog=page.getByRole('dialog')
  const filename='invoice-en-2.pdf'
  await dialog.locator('input[type=file]').setInputFiles([{name:filename,mimeType:'application/pdf',buffer:await readFile(resolve('../data/samples',filename))},
    {name:'broken.png',mimeType:'image/png',buffer:Buffer.from('bad image')}])
  await dialog.getByLabel('Données synthétiques').check()
  await dialog.getByRole('button',{name:'Importer (2)'}).click()
  await expect(dialog.getByText('1 accepté(s) · 1 refusé(s)')).toBeVisible({timeout: 20000})
  await dialog.getByRole('link',{name:'Suivre mes lots'}).click()
  await page.getByRole('link',{name:new RegExp(filename)}).first().click()
  await expect(page.getByRole('heading',{name:filename})).toBeVisible()
  await expect(page.getByLabel('Total',{exact:true})).toHaveValue('55.50',{timeout:30000})
  const total=page.locator('.field').filter({has:page.getByLabel('Total',{exact:true})})
  await total.getByRole('button',{name:/Source/}).click()
  await expect(page.locator('.focus-box')).toBeVisible()
  await page.getByLabel('Client',{exact:true}).fill('Client synthétique corrigé')
  await page.getByRole('button',{name:'Approuver'}).click()
  await expect(page.getByRole('status').filter({hasText:'Mise à jour enregistrée.'})).toBeVisible()
  const download = page.waitForEvent('download')
  await page.getByRole('button', {name: 'PDF', exact: true}).click()
  expect((await download).suggestedFilename()).toMatch(/\.pdf$/)
  await page.screenshot({path:info.outputPath('review-desktop.png'),fullPage:true})
  await page.setViewportSize({width:390,height:844})
  await expect(page.getByRole('button',{name:'Ouvrir le menu'})).toBeVisible()
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  await page.screenshot({path:info.outputPath('review-mobile.png'),fullPage:true})
  await page.goto('/workflows')
  await expect(page).toHaveURL(/\/$/)
  await expect(page.getByRole('heading', {name: 'Vue d’ensemble'})).toBeVisible()
  await page.getByRole('button', {name: 'Ouvrir le menu'}).click()
  const navigation = page.getByRole('navigation', {name: 'Navigation principale'})
  await expect(navigation.getByRole('link', {name: 'Workflows', exact: true})).toHaveCount(0)
  await navigation.getByRole('link', {name: 'Évaluation et qualité'}).click()
  await expect(page.getByRole('heading', {name: 'Évaluation et qualité'})).toBeVisible()
  await expect(page.getByRole('heading', {name: 'LangChain + ChromaDB', exact: true})).toBeVisible({timeout: 35000})
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  await page.screenshot({path:info.outputPath('quality-mobile.png'),fullPage:true})
  for (const [route, title] of [
    ['/documents', 'Documents'],
    ['/batches', 'Lots'],
    ['/review', 'File de revue IA'],
    ['/assistant', 'Assistant documentaire'],
    ['/models', 'Centre IA'],
    ['/analytics', 'Analytique'],
    ['/logs', 'Journal d’audit'],
    ['/settings', 'Paramètres'],
  ]) {
    await page.goto(route)
    await expect(page.getByRole('heading', {name: title, exact: true})).toBeVisible()
  }
})
