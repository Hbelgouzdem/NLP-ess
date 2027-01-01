# Démonstration privée sur Azure

La VM exécute le frontend, l'API, PostgreSQL, Redis, ChromaDB, Celery et Ollama. Les originaux, l'historique SQL, l'index et les modèles sont conservés dans les volumes Docker sur le disque de la VM. Prévoir une taille d'environ 4 vCPU, 16 Gio de RAM et 64 Gio de disque. Vérifier le quota, le prix de la taille choisie et la région dans l'abonnement avant de créer la VM.

## Créer l'infrastructure

Depuis PowerShell, installer [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli-windows) et s'authentifier avec `az login`. Sélectionner l'abonnement avec `az account set --subscription <identifiant>`. Remplacer les valeurs ci-dessous par la région autorisée, l'adresse IPv4 publique du poste qui réalisera la démonstration et le chemin de sa clé SSH publique. Vérifier la réussite de chaque commande Azure avant de continuer.

```powershell
$group = 'rg-docuflow-demo'
$vm = 'docuflow-demo'
$nsg = 'docuflow-demo-nsg'
$region = '<region-azure>'
$sourceIp = '<ipv4-publique-du-poste>/32'
$sshKey = '<chemin-vers-la-cle-publique>'

az group create --name $group --location $region
az network nsg create --resource-group $group --name $nsg
az network nsg rule create --resource-group $group --nsg-name $nsg --name AllowDemoSsh `
    --priority 100 --direction Inbound --access Allow --protocol Tcp `
    --source-address-prefixes $sourceIp --destination-port-ranges 22
az vm create --resource-group $group --name $vm --location $region --image Ubuntu2204 `
    --size Standard_B4as_v2 --storage-sku StandardSSD_LRS --os-disk-size-gb 64 `
    --admin-username azureuser --authentication-type ssh `
    --ssh-key-values $sshKey --nsg $nsg --nsg-rule NONE --public-ip-sku Standard
$vmIp = az vm show --resource-group $group --name $vm --show-details --query publicIps -o tsv
```

Le groupe de sécurité autorise SSH depuis l'adresse fournie. Les ports web et API sont liés à la boucle locale de la VM. Les opérations Azure sont consultables dans le journal d'activité du groupe de ressources.

## Installer et démarrer

Sur la VM, installer `curl`, `openssl` et [Docker Engine avec le module Compose](https://docs.docker.com/engine/install/ubuntu/). Depuis la racine du dépôt local, préparer un transfert contenant les fichiers d'exécution du commit courant. Le commit doit déjà inclure les fichiers de déploiement. Si la clé privée ne fait pas partie des identités SSH par défaut, fournir son chemin avec `-i` à chaque commande `ssh` ou `scp`.

```powershell
$bundle = Join-Path $env:TEMP 'docuflow-deploy.tar'
git archive --format=tar --output=$bundle HEAD compose.yaml backend frontend deploy/azure samples
if ($LASTEXITCODE -ne 0) { throw 'Préparation du transfert impossible.' }
scp $bundle "azureuser@${vmIp}:~/docuflow-deploy.tar"
ssh "azureuser@$vmIp"
```

Sur la VM, extraire le projet et démarrer la pile. La première exécution crée les secrets dans `.env` avec des droits restreints, télécharge les deux modèles Ollama, applique les migrations et vérifie les sondes HTTP. Pour mettre à jour le code, réutiliser le dossier du projet et son `.env`.

```bash
mkdir -p ~/docuflow
tar -xf ~/docuflow-deploy.tar -C ~/docuflow
cd ~/docuflow
sudo bash deploy/azure/start.sh
```

Utiliser les identifiants `ADMIN_USERNAME` et `ADMIN_PASSWORD` du `.env` sur la VM. Récupérer le mot de passe depuis le terminal administrateur avec `sudo sed -n 's/^ADMIN_PASSWORD=//p' .env` et réserver cette valeur à la connexion.

## Ouvrir et vérifier la démonstration

```powershell
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:15173:127.0.0.1:5173 `
    -L 127.0.0.1:18000:127.0.0.1:8000 "azureuser@$vmIp"
```

Ouvrir <http://127.0.0.1:15173>. Vérifier <http://127.0.0.1:18000/ready>, puis se connecter et importer un PDF synthétique depuis `samples/pdf`. Attendre le traitement par Celery, ouvrir une preuve dans le document et rechercher une référence dans l'assistant. L'activité et la revue conservent l'historique de ces opérations.

Après la démonstration, `az vm deallocate --resource-group $group --name $vm` arrête la facturation du calcul. Le disque et l'adresse IP peuvent rester facturés. Pour reprendre, utiliser `az vm start --resource-group $group --name $vm` et rouvrir le tunnel.

## Adresse HTTPS de la démonstration existante

La VM de démonstration dispose aussi d'un nom DNS Azure et d'un proxy Caddy. Le proxy écoute sur les ports 80 et 443, redirige HTTP vers HTTPS et transmet les requêtes au frontend sur la boucle locale de la VM. La configuration du proxy est installée sur la VM dans `/opt/docuflow-public/Caddyfile`. Le navigateur accède à l'application sans tunnel et la consultation des documents exige une session authentifiée.

- [Application de démonstration](https://docuflow-demo-hbelgouzdem.belgiumcentral.cloudapp.azure.com/)
- [Sonde de disponibilité](https://docuflow-demo-hbelgouzdem.belgiumcentral.cloudapp.azure.com/ready)

Pour mettre à jour l'application sur cette VM, utiliser la procédure de transfert et de démarrage ci-dessus. La publication des images par GitHub Actions et le déploiement sur la VM sont deux opérations distinctes.
