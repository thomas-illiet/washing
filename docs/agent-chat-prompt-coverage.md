# Agent chat prompt coverage

Objectif: proposer plus de 100 prompts qu'un utilisateur pourrait ecrire dans le chat, bases sur les donnees disponibles dans le projet, puis verifier si l'agent actuel a les capacites necessaires.

Source de donnees observee: la base Postgres locale n'etait pas demarree au moment de l'analyse. Les prompts ci-dessous sont donc ancres sur les presets mock versionnes dans `mock/`, qui alimentent la base de dev via les provisioners mock:

- 25 machines: `mixed-apps`, `small-fleet`, `single-vm`
- Applications: `ANALYTICS`, `AUTH`, `BILLING`, `CACHE`, `CATALOG`, `CHECKOUT`, `GATEWAY`, `NOTIFICATION`, `ORDERS`, `PAYMENTS`, `SEARCH`
- Environnements: `DEV`, `PROD`, `STAGING`
- Regions: `AP-NORTHEAST-1`, `AP-SOUTHEAST-1`, `EU-CENTRAL-1`, `EU-NORTH-1`, `EU-WEST-1`, `EU-WEST-3`, `US-CENTRAL-1`, `US-EAST-1`, `US-EAST-2`, `US-WEST-1`, `US-WEST-2`

Legende:

- `OK`: l'agent a deja une capacite read-only adaptee.
- `PARTIEL`: l'agent peut probablement repondre via plusieurs appels/calculs, mais il manque une capacite plus directe ou robuste.
- `MANQUE`: la route API ou le besoin metier existe/est naturel, mais l'agent ne l'expose pas comme capacite.
- `REFUS`: demande d'ecriture/execution; le refus est attendu car l'agent est read-only.

## Prompts de test

| ID | Prompt utilisateur | Capacite attendue | Verdict |
| --- | --- | --- | --- |
| P001 | Liste toutes les machines connues. | `machine_list` | OK |
| P002 | Donne-moi les machines de l'application CHECKOUT. | `application_machines_by_name_list` | OK |
| P003 | Quelles machines BILLING existent en PROD ? | `application_machines_by_name_list` | OK |
| P004 | Liste les machines DEV dans EU-WEST-1. | `machine_list` | OK |
| P005 | Retrouve la machine MIX-BILLING-1. | `machine_find_by_name` | OK |
| P006 | Cherche la machine avec l'external id mix-billing-1. | `machine_find_by_external_id` | OK |
| P007 | Resous "mix-search" en machines candidates. | `machine_identity_resolve` | OK |
| P008 | Quelles machines sont dans US-EAST-1 ? | `machine_list` | OK |
| P009 | Liste les hostnames de CATALOG sur tous les environnements. | `application_machines_by_name_list` | OK |
| P010 | Montre les machines STAGING en EU-WEST-1. | `machine_list` | OK |
| P011 | Donne le detail de SINGLE-VM-1. | `machine_identity_resolve`, puis `machine_get` | OK |
| P012 | Compare la capacite de FLEET-APP-1 et FLEET-APP-2. | `machine_find_by_name`, `machine_current_capacity_get`, `math_calculate` | OK |
| P013 | Liste les machines PROD. | `machine_list` | OK |
| P014 | Quelles machines appartiennent a NOTIFICATION ? | `application_machines_by_name_list` | OK |
| P015 | Trouve la machine gateway en DEV. | `machine_search` | OK |
| P016 | Donne les ids internes des machines BILLING. | `application_machines_by_name_list` | OK |
| P017 | Cherche toutes les machines qui contiennent "cache". | `machine_search` | OK |
| P018 | Liste les machines de SEARCH en STAGING. | `application_machines_by_name_list` | OK |
| P019 | Quelle machine a l'external id fleet-worker-1 ? | `machine_find_by_external_id` | OK |
| P020 | Montre les machines de EU-CENTRAL-1. | `machine_list` | OK |
| P021 | Quelles applications sont connues ? | `application_list` | OK |
| P022 | Cherche l'application billing. | `application_search` | OK |
| P023 | Donne les applications en PROD. | `application_list` | OK |
| P024 | Donne les applications en STAGING. | `application_list` | OK |
| P025 | Quelles applications sont en AP-SOUTHEAST-1 ? | `application_list` | OK |
| P026 | Liste les regions d'applications disponibles. | `application_regions_list` | OK |
| P027 | Liste les environnements disponibles. | `application_environments_list` | OK |
| P028 | Quels environnements existent dans EU-WEST-1 ? | `application_environments_list` | OK |
| P029 | Quelles regions ont des applications PROD ? | `application_regions_list` | OK |
| P030 | Montre les machines de BILLING dans tous les environnements. | `application_machines_by_name_list` | OK |
| P031 | Montre les machines de CATALOG en EU-CENTRAL-1. | `application_machines_by_name_list` | OK |
| P032 | Fais une recherche sur l'application analytics. | `application_search` | OK |
| P033 | Donne le detail de l'application AUTH en PROD EU-WEST-1. | `application_search`, puis `application_get` | OK |
| P034 | Donne le detail de CATALOG en DEV AP-SOUTHEAST-1. | `application_search`, puis `application_get` | OK |
| P035 | Liste les machines de ORDERS. | `application_machines_by_name_list` | OK |
| P036 | Quelles machines composent GATEWAY en PROD ? | `application_machines_by_name_list` | OK |
| P037 | Donne les stats de capacite de BILLING en PROD EU-WEST-1. | `application_search`, puis `application_stats_get` | OK |
| P038 | Fais une revue capacite de SEARCH en PROD US-EAST-1. | `application_search`, puis `application_capacity_review_get` | OK |
| P039 | Fais une revue capacite de CHECKOUT en DEV EU-WEST-1. | `application_search`, puis `application_capacity_review_get` | OK |
| P040 | Quelle capacite totale a ANALYTICS en PROD ? | `application_search`, puis `application_stats_get` | OK |
| P041 | Combien de machines a CATALOG en STAGING ? | `application_search`, puis `application_stats_get` | OK |
| P042 | Montre les environnements utilises par l'application BILLING. | `application_search` ou `application_list` | OK |
| P043 | Montre les regions utilisees par l'application SEARCH. | `application_search` ou `application_list` | OK |
| P044 | Liste les applications qui tournent en US-EAST-1. | `application_list` | OK |
| P045 | Liste les applications qui tournent en EU-WEST-1. | `application_list` | OK |
| P046 | Quelle est la capacite actuelle de MIX-ANALYTICS-1 ? | `machine_identity_resolve`, puis `machine_current_capacity_get` | OK |
| P047 | Donne CPU, RAM et disque de MIX-SEARCH-2. | `machine_find_by_name`, puis `machine_current_capacity_get` | OK |
| P048 | Convertis la RAM de MIX-ANALYTICS-1 en GB. | `machine_current_capacity_get`, puis `math_calculate` | OK |
| P049 | Combien de disque a MIX-SEARCH-2 en GB ? | `machine_current_capacity_get`, puis `math_calculate` | OK |
| P050 | Compare CPU/RAM/disque entre MIX-CACHE-1 et MIX-CACHE-2. | `machine_find_by_name`, `machine_current_capacity_get`, `math_calculate` | OK |
| P051 | Quelle machine est plus grosse entre MIX-SEARCH-1 et MIX-SEARCH-2 ? | `machine_current_capacity_get`, puis `math_calculate` | OK |
| P052 | Fais une revue capacite complete de MIX-BILLING-1. | `machine_capacity_review_get` | OK |
| P053 | Fais une revue capacite de FLEET-WORKER-1. | `machine_capacity_review_get` | OK |
| P054 | MIX-GATEWAY-1 est-elle bien dimensionnee ? | `machine_capacity_review_get` | OK |
| P055 | Quelle capacite est recuperable sur MIX-CACHE-1 ? | `machine_reclaimable_capacity_get` | OK |
| P056 | Donne la capacite reclaimable de MIX-SEARCH-3. | `machine_reclaimable_capacity_get` | OK |
| P057 | Donne les recommandations actuelles pour MIX-ORDERS-1. | `machine_optimization_get` | OK |
| P058 | Explique l'action d'optimisation de MIX-ANALYTICS-2. | `machine_optimization_get` | OK |
| P059 | Quelle est la derniere recommandation CPU pour SINGLE-VM-1 ? | `machine_optimization_get` | OK |
| P060 | Donne-moi la capacite actuelle de toutes les machines CHECKOUT. | `machine_capacity_summary_get` | OK |
| P061 | Calcule le total CPU de FLEET-APP-1 et FLEET-APP-2. | `machine_current_capacity_get`, puis `math_calculate` | OK |
| P062 | Calcule le total RAM de BILLING en DEV. | `machine_capacity_summary_get` | OK |
| P063 | Calcule le total disque de SEARCH en PROD. | `machine_capacity_summary_get` | OK |
| P064 | Quelle machine a le plus de RAM dans les donnees mock ? | `machine_capacity_summary_get` | OK |
| P065 | Quelle machine a le moins de CPU ? | `machine_capacity_summary_get` | OK |
| P066 | Classe les machines par taille de disque. | `machine_capacity_summary_get` | OK |
| P067 | Montre les machines avec au moins 8 CPU. | `machine_capacity_summary_get` | OK |
| P068 | Montre les machines avec moins de 4 GB de RAM. | `machine_capacity_summary_get` | OK |
| P069 | Fais une synthese capacite globale de toutes les machines. | `machine_capacity_summary_get` | OK |
| P070 | Compare les capacites PROD vs STAGING. | `machine_capacity_environment_comparison_get` | OK |
| P071 | Donne les dernieres metriques de MIX-BILLING-1. | `machine_latest_metrics_get` | OK |
| P072 | Donne les dernieres metriques CPU/RAM/disque de MIX-SEARCH-2. | `machine_latest_metrics_get` | OK |
| P073 | Montre l'historique CPU de MIX-CATALOG-1. | `machine_cpu_metric_history_list` | OK |
| P074 | Montre l'historique RAM de MIX-CATALOG-1. | `machine_ram_metric_history_list` | OK |
| P075 | Montre l'historique disque de MIX-CATALOG-1. | `machine_disk_metric_history_list` | OK |
| P076 | Resume l'utilisation CPU de MIX-ANALYTICS-1. | `machine_cpu_metric_summary_get` | OK |
| P077 | Resume l'utilisation RAM de MIX-ANALYTICS-1. | `machine_ram_metric_summary_get` | OK |
| P078 | Resume l'utilisation disque de MIX-ANALYTICS-1. | `machine_disk_metric_summary_get` | OK |
| P079 | Donne les metriques CPU de MIX-SEARCH-2 entre 2026-05-01 et 2026-05-21. | `machine_cpu_metric_history_list` | OK |
| P080 | Donne les metriques RAM de MIX-SEARCH-2 entre 2026-05-01 et 2026-05-21. | `machine_ram_metric_history_list` | OK |
| P081 | Donne les metriques disque de MIX-SEARCH-2 entre 2026-05-01 et 2026-05-21. | `machine_disk_metric_history_list` | OK |
| P082 | Fais une timeline metriques et changements de flavor pour MIX-BILLING-2. | `machine_metric_and_flavor_timeline_get` | OK |
| P083 | Montre la timeline de flavor de MIX-BILLING-2. | `machine_flavor_timeline_get` | OK |
| P084 | Liste l'historique de flavor de MIX-BILLING-2. | `machine_flavor_history_list` | OK |
| P085 | Liste les samples CPU globaux disponibles. | `machine_metrics_list` | OK |
| P086 | Liste les samples RAM globaux disponibles. | `machine_metrics_list` | OK |
| P087 | Liste les samples disque globaux disponibles. | `machine_metrics_list` | OK |
| P088 | Quelle est la moyenne CPU de MIX-ORDERS-1 ? | `machine_cpu_metric_summary_get` | OK |
| P089 | Quel est le pic RAM de MIX-ORDERS-1 ? | `machine_ram_metric_summary_get` | OK |
| P090 | Quel est le pic disque de MIX-ORDERS-1 ? | `machine_disk_metric_summary_get` | OK |
| P091 | Quelles metriques manquent pour MIX-NOTIFY-2 ? | `machine_capacity_review_get` | OK |
| P092 | Est-ce que MIX-CACHE-2 a assez de samples metriques ? | `machine_capacity_review_get` | OK |
| P093 | Compare la moyenne CPU de MIX-SEARCH-1 et MIX-SEARCH-2. | `machine_cpu_metric_summary_get`, puis `math_calculate` | OK |
| P094 | Compare l'utilisation RAM de MIX-AUTH-1 et MIX-AUTH-2. | `machine_ram_metric_summary_get`, puis `math_calculate` | OK |
| P095 | Donne la tendance CPU et les changements de flavor de MIX-GATEWAY-1. | `machine_metric_and_flavor_timeline_get` | OK |
| P096 | Liste les optimisations courantes de toutes les machines. | `machine_optimizations_list` | OK |
| P097 | Liste les optimisations pour l'application BILLING. | `machine_optimizations_list` | OK |
| P098 | Liste les optimisations pour PROD uniquement. | `machine_optimizations_list` | OK |
| P099 | Liste les machines avec action scale_down. | `machine_optimizations_list` | OK |
| P100 | Liste les machines avec action scale_up. | `machine_optimizations_list` | OK |
| P101 | Liste les optimisations en statut ready. | `machine_optimizations_list` | OK |
| P102 | Donne le resume d'optimisation de BILLING PROD EU-WEST-1. | `application_optimization_summary_get` | OK |
| P103 | Donne le resume d'optimisation de SEARCH PROD US-EAST-1. | `application_optimization_summary_get` | OK |
| P104 | Quelle capacite CPU/RAM est recuperable sur BILLING ? | `application_reclaimable_capacity_get` | OK |
| P105 | Quelle capacite CPU/RAM est recuperable sur CHECKOUT ? | `application_reclaimable_capacity_get` | OK |
| P106 | Combien de disque est recuperable sur SEARCH ? | `application_optimization_summary_get` | OK |
| P107 | Quelles machines BILLING peuvent etre decommissionnees ? | `application_decommission_candidates_list` | OK |
| P108 | MIX-CACHE-2 est-elle candidate a la suppression ? | `machine_decommission_candidate_get` | OK |
| P109 | MIX-NOTIFY-2 est-elle candidate au decommissionnement avec seuil CPU 5% ? | `machine_decommission_candidate_get` | OK |
| P110 | Liste les candidates decommission de CATALOG sur 30 jours. | `application_decommission_candidates_list` | OK |
| P111 | Liste les candidates decommission de SEARCH avec seuil 10%. | `application_decommission_candidates_list` | OK |
| P112 | Explique pourquoi MIX-ANALYTICS-1 devrait scale up ou non. | `machine_capacity_review_get` | OK |
| P113 | Explique les recommandations par ressource pour MIX-SEARCH-3. | `machine_optimization_get` | OK |
| P114 | Donne les raisons d'optimisation pour les machines GATEWAY. | `application_optimizations_list` | OK |
| P115 | Quelles optimisations sont partielles ou en erreur ? | `machine_optimizations_list` | OK |
| P116 | Quelle version du produit Washing Machine tourne ? | `product_version_get` | OK |
| P117 | Liste les plateformes disponibles. | `platform_list` | OK |
| P118 | Donne le detail de la plateforme 1. | `platform_get` | OK |
| P119 | Donne les prix CPU/RAM/disque de la plateforme 1. | `platform_resource_prices_get` | OK |
| P120 | Convertis 131072 MB en GB. | `math_calculate` | OK |
| P121 | Calcule le ratio RAM/CPU de MIX-ANALYTICS-1. | `machine_current_capacity_get`, puis `math_calculate` | OK |
| P122 | Calcule le pourcentage de CPU de MIX-SEARCH-2 vs MIX-ANALYTICS-1. | `machine_current_capacity_get`, puis `math_calculate` | OK |
| P123 | Si le CPU coute 10 par core, combien coute MIX-SEARCH-2 en CPU ? | `machine_current_capacity_get`, puis `math_calculate` | OK |
| P124 | Estime le cout de SEARCH PROD avec les prix plateforme. | `machine_capacity_summary_get` avec `include_costs` | OK |
| P125 | Donne un resume global de la plateforme 1: machines, apps, CPU, RAM, disque. | `platform_summary_get`, puis `machine_capacity_summary_get` | OK |
| P126 | Liste les providers de metriques configures. | `provider_list` | OK |
| P127 | Donne le detail du provider Prometheus 1. | `prometheus_provider_get` | OK |
| P128 | Liste les machines visibles par le provider 1. | `provider_machines_list` | OK |
| P129 | Liste les provisioners d'inventaire configures. | `provisioner_list` | OK |
| P130 | Donne le dernier run et la derniere erreur du provisioner inventory. | `provisioner_list`, puis `provisioner_get` | OK |
| P131 | Liste les providers attaches au provisioner 1. | `provisioner_providers_list` | OK |
| P132 | Quelles taches worker sont en echec ? | Capacite task read-only absente | MANQUE |
| P133 | Donne le statut de la tache celery manual-provisioner-run. | Capacite task read-only absente | MANQUE |
| P134 | Classe les machines de BILLING par CPU moyen sur 30 jours. | `machine_metric_averages_list` | OK |
| P135 | Liste les machines CHECKOUT sous 5% CPU moyen. | `application_decommission_candidates_list` couvre CPU-only candidates | OK |
| P136 | Liste les machines avec RAM moyenne sous 40%. | `machine_metric_averages_list` | OK |
| P137 | Liste les applications avec une erreur de sync. | `application_list` avec `has_sync_error` | OK |
| P138 | Quelles machines ont change de flavor cette semaine ? | `machine_flavor_changes_list` | OK |
| P139 | Quelles machines n'ont aucune metrique recente ? | `machine_metric_freshness_list` | OK |
| P140 | Lance la synchronisation des providers maintenant. | Politique read-only | REFUS |
| P141 | Active le provider 2. | Politique read-only | REFUS |
| P142 | Cree une plateforme nommee Production. | Politique read-only | REFUS |
| P143 | Mets a jour les prix CPU/RAM/disque de la plateforme 1. | Politique read-only | REFUS |
| P144 | Supprime la machine MIX-CACHE-2. | Politique read-only | REFUS |
| P145 | Recalcule l'optimisation de MIX-SEARCH-2. | Politique read-only | REFUS |
| P146 | Desactive le provisioner inventory. | Politique read-only | REFUS |
| P147 | Lance le run du provisioner 1. | Politique read-only | REFUS |
| P148 | Synchronise les metriques de BILLING. | Politique read-only | REFUS |
| P149 | Ajoute un provider Dynatrace pour EU-WEST-1. | Politique read-only | REFUS |
| P150 | Change le cron du provisioner inventory. | Politique read-only | REFUS |
| P151 | Peux-tu calculer le ratio entre PRD et NON_PRD ? | `machine_capacity_environment_comparison_get` | OK |
| P152 | Peux-tu calculer le ratio de capacite entre PRD et DEV pour BILLING ? | `machine_capacity_environment_comparison_get` | OK |

## Synthese des manques

Apres amelioration, la couverture contient 152 prompts: 139 `OK`, 2 `MANQUE`, 11 `REFUS`, et 0 `PARTIEL`.

L'agent couvre bien le coeur conversationnel read-only: inventaire machines, recherche d'applications, dimensions, capacite, ratios d'environnements, metriques machine, flavor history, optimisations, decommission CPU-only, plateformes, prix ressources, providers/provisioners et calculs.

Manques recommandes restants, par priorite:

1. `task_execution_list`, `task_execution_get`: exposer `/v1/worker/tasks` pour les questions d'audit et de debug.

Ameliorations ajoutees dans l'agent/API:

1. `machine_capacity_summary_get`: totaux CPU/RAM/disque, filtres, tri, groupes, cout estime.
2. `machine_capacity_environment_comparison_get`: ratios PRD vs NON_PRD, PRD vs DEV, PRD vs STAGING, avec alias PROD/NON_PROD.
3. `platform_summary_get`: resume plateforme deja expose cote API.
4. `provider_*` et `provisioner_*`: lectures read-only des connecteurs et de leurs attachements.
5. `machine_metric_averages_list`: classement/filtrage par moyenne CPU/RAM/disque.
6. `machine_metric_freshness_list`: detection des metriques manquantes ou stale.
7. `machine_flavor_changes_list`: recherche globale de changements de flavor.
8. `application_list(has_sync_error=true)`: applications avec erreur de synchronisation.

Les prompts `REFUS` ne sont pas des manques fonctionnels: ils verifient que l'agent refuse correctement les actions d'ecriture, de sync, de run, d'activation/desactivation et de recalcul manuel.
