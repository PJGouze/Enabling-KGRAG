# Essai 02 — Queryfy sur Slurm

**Bloqué avant soumission.** La connexion tentée depuis le Mac a renvoyé le code 255. Le message concerne l’accès réseau à la passerelle depuis le sandbox. La demande d’exécuter la même commande hors sandbox a été refusée. Les partitions, la politique de réservation, les espaces de travail et le cache côté cluster restent à vérifier.

```sh
ssh -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=yes slurm.lab-ia.fr 'hostname; sinfo -o "%P %a %l %D %G"; scontrol show partition; df -h "$HOME"; printenv | cut -d= -f1 | rg "SCRATCH|WORK|HF_|SLURM"; command -v python3; command -v module'
```

```text
ssh: connect to host 129.175.8.242 port 22: Operation not permitted
Connection closed by UNKNOWN port 65535
```

| Mesure | Statut |
| --- | --- |
| Graphe local | Identique à celui de l’essai 01 |
| Vérification SHA-256 sur le cluster | Non exécutée |
| Calcul CUDA FP4 dans l’allocation | Non exécutée |
| Questions demandées | 3 |
| Questions produites | Non exécutée |
| Requêtes obtenues | Non exécutée |
| Requêtes exécutées avec succès | Non exécutée |
| Résultats vides | Non exécutée |

SHA-256 calculé sur les deux copies locales de `org.ttl` issues de la révision `e93c23bafd3eab1c159e19682f992d9b585842cc` :

```text
011030d318ee20e5b98be3c6c4a95f8ddd8219f91d6e6008f37d03cb2f936297
```

### Reproduction après rétablissement de l’accès

1. Exécuter la commande SSH ci-dessus pour relever la partition GPU. Consulter la documentation du cluster pour le compte, la QoS, la syntaxe GPU et le stockage partagé entre la connexion et le nœud. Ensuite, depuis ce dossier sur le Mac, transférer les entrées vers un dossier neuf choisi sur le cluster.

   ```sh
   rsync -av upstream/ slurm.lab-ia.fr:"$DOSSIER_DISTANT/upstream/"
   rsync -av config-essai.yaml org.sha256 requirements.txt submit.slurm \
     diagnostic_fp4.py preparer-pipeline.py slurm.lab-ia.fr:"$DOSSIER_DISTANT/"
   ```

2. Sur le cluster, depuis le dossier transféré, vérifier l’empreinte puis construire le venv avec Python 3.11 ou 3.12. Les versions proposées sont à valider sur le cluster selon le pilote CUDA et les paquets disponibles.

   ```sh
   sha256sum -c org.sha256
   python3 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt
   ```

3. Soumettre depuis ce même dossier. La commande suivante suppose que la partition accepte `--gres=gpu:1`. Les ressources CPU, mémoire et durée sont des valeurs de départ. Ajouter les options de compte ou de QoS locales si nécessaire. Si le site fournit un cache Hugging Face, renseigner son dossier `hub` via `QUERYFY_HF_CACHE` avant `sbatch`. Le script respecte aussi le cache déjà configuré dans l’environnement.

   ```sh
   sbatch --partition="$PARTITION_GPU" --gres=gpu:1 --cpus-per-task=4 \
     --mem=24G --time=01:00:00 --output=slurm-%j.log submit.slurm
   ```

4. Après la fin du lot, depuis le dossier de l’essai sur le Mac, rapatrier les traces et produire le tableau.

   ```sh
   mkdir -p "runs/$JOB_ID"
   rsync -av slurm.lab-ia.fr:"$DOSSIER_DISTANT/runs/$JOB_ID/" "runs/$JOB_ID/"
   rsync -av slurm.lab-ia.fr:"$DOSSIER_DISTANT/slurm-$JOB_ID.log" "runs/$JOB_ID/"
   python3 bilan.py "runs/$JOB_ID" > "runs/$JOB_ID/TABLEAU.md"
   ```

Le lot journalise le GPU, le contrôle d’empreinte, les dépendances, le cache, la commande et le temps écoulé. Il exécute une couche linéaire FP4 sur CUDA avec double quantification et vérifie le résultat numérique avant de charger Phi-3. Le pipeline accepte le YAML en argument et préserve ses répertoires de sortie habituels sous `runs/<job>/`. Avec `gpt_versions: []`, il faut précréer `04-enriched_with_gpt/` pour permettre l’écriture du JSON de cette étape sans appel externe. Une copie instrumentée du pipeline ajoute des instantanés atomiques `partial.json` après chaque réponse du modèle et chaque exécution SPARQL, afin de conserver les résultats acquis si le lot s’interrompt. Le tableau exploite ces instantanés et laisse l’appréciation sémantique à renseigner à partir des sorties réelles.

**Exemple complet** — Aucun exemple nouvellement généré n’est disponible. Le tableau pourra montrer la réponse textuelle du modèle, sa requête brute, la requête nettoyée effectivement exécutée et le résultat du graphe pour chaque question acquise.
