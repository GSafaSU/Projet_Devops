*** Settings ***
Documentation     Tests d'acceptation de l'API : vérifient le déploiement de l'extérieur, par HTTP.
...               Prérequis : application déployée et joignable à ${ADRESSE}.
...               Usage : robot --outputdir resultats tests/
Library           RequestsLibrary
Library           String
Suite Setup       Attendre que l'API soit prête


*** Variables ***
# NodePort du Service « api » ; autre cible possible avec : robot --variable ADRESSE:<url> tests/
${ADRESSE}        http://localhost:30080


*** Test Cases ***
L'API est vivante
    ${reponse}=    GET    ${ADRESSE}/health    expected_status=200
    Should Be Equal    ${reponse.json()}[status]    ok

L'API est prête et joint sa base
    ${reponse}=    GET    ${ADRESSE}/ready    expected_status=200
    Should Be Equal    ${reponse.json()}[status]    ready

Une tâche créée apparaît dans la liste
    # Titre unique : le test reste valable même si la base contient déjà des tâches
    ${suffixe}=    Generate Random String    8
    ${titre}=    Set Variable    Test Robot ${suffixe}
    ${corps}=    Create Dictionary    title=${titre}
    ${reponse}=    POST    ${ADRESSE}/tasks    json=${corps}    expected_status=201
    Should Be Equal    ${reponse.json()}[title]    ${titre}
    ${liste}=    GET    ${ADRESSE}/tasks    expected_status=200
    Should Contain    ${liste.text}    ${titre}

Les mesures sont publiées pour Prometheus
    ${reponse}=    GET    ${ADRESSE}/metrics    expected_status=200
    Should Contain    ${reponse.text}    http_requests_total

Une tâche sans titre est refusée
    ${corps}=    Create Dictionary
    POST    ${ADRESSE}/tasks    json=${corps}    expected_status=422


*** Keywords ***
Attendre que l'API soit prête
    Wait Until Keyword Succeeds    60s    2s    GET    ${ADRESSE}/ready    expected_status=200