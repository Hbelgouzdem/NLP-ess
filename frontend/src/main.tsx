/** Point d'entrée React et chargement local de la typographie. */
import '@fontsource-variable/inter'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { App } from './app/App'
import { LocaleProvider } from './lib/locale'
import './styles/global.css'

createRoot(document.getElementById('root')!).render(<BrowserRouter><LocaleProvider><App/></LocaleProvider></BrowserRouter>)
