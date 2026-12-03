# Exigences restantes et périmètre de la première diffusion

La matrice v9 conserve les 124 identifiants. Chacune des 27 lignes non complètement vérifiées de v8 conserve son statut historique dans V8 Status et reçoit une disposition et une justification spécifique. F3.07 passe au statut vérifié pour les identifiants de formulation et de contexte. Les 26 autres restent ouvertes. Les descriptions de Nobel-full, du volume accepté, des rôles et de l’incertitude ont été réactualisées. [Matrice v9](IMPLEMENTATION-MATRIX-v9.json)

| Niveau | Exigences ou tâches | Traitement |
|---|---|---|
| Diffusion bloquée | F12.12 | Valider licence projet, droits de chaque famille d’artefacts, liste de diffusion et archive publique. |
| Documentation à stabiliser | F3.04, F5.10 | Décrire la version des identités sémantiques et distinguer capacité et effectif effectivement généré ou accepté. |
| Limites acceptables pour un cœur local | F1.06, F1.07, F2.05, F2.07, F2.08, F2.09, F3.05, F3.08, F3.09, F4.04, F4.08, F6.01, F7.02, F13.17 | Déclarer RDF assertionnel monographe, motifs connexes à arc relationnel, budgets, gardes portables limitées, provenance des témoins bornée et coûts humains non mesurés. |
| Expériences indépendantes | F8.10, F9.07, F10.02–F10.04, F10.06, F10.10–F10.11, F13.16 | Calibrer la validation libre, mesurer les biais, recueillir les annotations et exécuter des comparaisons externes sur des partitions approuvées. |

Le paquet de vérification doit encore réussir une installation neuve avec les distributions amont du lock. Pour les cinq contrôles graphiques, prévoir un environnement préparé avec Streamlit et reprendre les mêmes tests, dont le scénario Composer. Le contrôle dans l’environnement disponible confirme l’absence de la dépendance et ne montre pas de régression applicative observable. [Sondes graphiques](controles/gui-probe.json) · [Trace d’installation](controles/offline-install.json)
