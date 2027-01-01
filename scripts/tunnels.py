"""Donne accès en local aux interfaces de supervision (Prometheus, Grafana, Alertmanager).

Ouvre un « kubectl port-forward » par service et relance ceux qui s'interrompent.

Prérequis : kubectl configuré sur le cluster, pile de supervision installée par Helm
(release « monitoring », namespace « monitoring »).
Usage : python3 scripts/tunnels.py   (Ctrl+C ferme tous les tunnels)
"""
import subprocess
import time

# Nom affiché : (Service Kubernetes, « port local:port du Service »)
TUNNELS = {
    "Prometheus": ("svc/monitoring-kube-prometheus-prometheus", "9090:9090"),
    "Grafana": ("svc/monitoring-grafana", "3000:80"),
    "Alertmanager": ("svc/monitoring-kube-prometheus-alertmanager", "9093:9093"),
}

def ouvrir(service, ports):
    """Lance un port-forward en arrière-plan et retourne son processus (stderr reste affiché)."""
    return subprocess.Popen(
        ["kubectl", "port-forward", "-n", "monitoring", service, ports],
        stdout=subprocess.DEVNULL,
    )

def main():
    """Ouvre tous les tunnels et les surveille jusqu'à l'interruption par Ctrl+C."""
    processus = {}
    for nom, (service, ports) in TUNNELS.items():
        processus[nom] = ouvrir(service, ports)
        print(f"{nom} : http://localhost:{ports.split(':')[0]}")
    print("Tunnels ouverts. Ctrl+C pour tout fermer.")
    try:
        while True:
            time.sleep(2)
            for nom, p in processus.items():
                if p.poll() is not None:  # processus terminé : tunnel à rouvrir
                     print(f"{nom} : tunnel coupé, réouverture")
                     processus[nom] = ouvrir(*TUNNELS[nom])
    except KeyboardInterrupt:
        print("Fermeture des tunnels")
    finally:
        for p in processus.values():
            p.terminate()

if __name__ =="__main__":
    main()