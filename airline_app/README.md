# Airline Passenger Satisfaction API

Ett Flask-API som förutsäger om en flygpassagerare är nöjd eller inte.
Modellen är en Random Forest som tränats på datasetet *Airline Passenger Satisfaction*
från Kaggle. Hela pipelinen (förbehandling + modell) är sparad i `airline_model.joblib`,
så API:et tar emot rådata och sköter förbehandlingen själv.

## Filer

- `app.py` – själva API:et
- `airline_model.joblib` – den tränade pipelinen
- `requirements.txt` – paket som behövs

## Installation

Kräver Python 3.11 eller senare.

```bash
cd airline_app
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Mac/Linux
pip install -r requirements.txt
```

## Starta API:et

```bash
python app.py
```

API:et körs på `http://127.0.0.1:5000`. Servern måste vara igång när man gör anrop.


## Endpoints

| Metod | Adress | Beskrivning |
|---|---|---|
| GET | `/` | Kontrollerar att API:et är igång |
| POST | `/predict` | Tar emot en passagerare som JSON och returnerar en förutsägelse |
`/predict` måste anropas med POST, t.ex. via curl, Python requests eller Insomnia.
Öppnar man adressen i webbläsaren får man "Method Not Allowed", eftersom webbläsaren skickar GET.

### POST /predict

Alla 18 fält måste skickas med. Textfälten har bara vissa tillåtna värden:

- `Customer Type`: "Loyal Customer" eller "disloyal Customer"
- `Type of Travel`: "Business travel" eller "Personal Travel"
- `Class`: "Business", "Eco" eller "Eco Plus"

Övriga fält är siffror. Servicebetygen är mellan 0 och 5.



## Exempelanrop

### Med curl
Fungerar i terminalen på Mac/Linux eller i Git Bash på Windows.

```bash
 curl --request POST \
  --url http://127.0.0.1:5000/predict \
  --header 'Content-Type: application/json' \
  --header 'Authorization: Bearer <din-token>' \
  --data '{
  "Customer Type": "Loyal Customer",
  "Age": 40,
  "Type of Travel": "Business travel",
  "Class": "Business",
  "Flight Distance": 2000,
  "Inflight wifi service": 4,
  "Ease of Online booking": 4,
  "Food and drink": 5,
  "Online boarding": 5,
  "Seat comfort": 5,
  "Inflight entertainment": 5,
  "On-board service": 5,
  "Leg room service": 4,
  "Baggage handling": 5,
  "Checkin service": 4,
  "Inflight service": 5,
  "Cleanliness": 5,
  "Departure Delay in Minutes": 0
}'
```
**Svar på curl-exemplet ovan:**
{
	"prediction": "satisfied",
	"probabilities": {
		"neutral or dissatisfied": 0.0,
		"satisfied": 1.0
	}
}

**Med Python (requests):**
Kräver `pip install requests`.Exemplet loggar in först och använder sedan token automatiskt.

````python
import requests

BASE_URL = "http://127.0.0.1:5000"

# 1. Logga in och hämta token
login = requests.post(f"{BASE_URL}/login", json={"username": "larare", "password": "test456"})
token = login.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# 2. Skicka en passagerare
payload = {
    "Customer Type": "Loyal Customer",
    "Age": 40,
    "Type of Travel": "Personal Travel",
    "Class": "Eco",
    "Flight Distance": 2000,
    "Inflight wifi service": 4,
    "Ease of Online booking": 4,
    "Food and drink": 5,
    "Online boarding": 5,
    "Seat comfort": 5,
    "Inflight entertainment": 5,
    "On-board service": 5,
    "Leg room service": 4,
    "Baggage handling": 5,
    "Checkin service": 4,
    "Inflight service": 5,
    "Cleanliness": 5,
    "Departure Delay in Minutes": 120
}

response = requests.post(f"{BASE_URL}/predict", json=payload, headers=headers)
print(response.status_code)
print(response.json())
```

**Svar på Python-exemplet ovan:**

```json
{
	"prediction": "neutral or dissatisfied",
	"probabilities": {
		"neutral or dissatisfied": 0.7,
		"satisfied": 0.3
	}
}
```
### Test i Insomnia

![Anrop till /predict i Insomnia](images_insomnia_predict.png)

## Felhantering

Felaktig indata ger statuskod **400** och ett felmeddelande, till exempel:

| Fel | Svar |
|---|---|
| Ett fält saknas | `{"error": "missing fields: ['Age']"}` |
| Text i ett sifferfält | `{"error": "'Age' must be a number"}` |
| Otillåtet värde | `{"error": "'Class' must be one of ['Business', 'Eco', 'Eco Plus']"}` |
| Ingen eller ogiltig token | **401** `{"msg": "Missing Authorization Header"}` |
| Fel användarnamn/lösenord | **401** `{"error": "wrong username or password"}` |


| Metod | Adress | Token krävs | Beskrivning |
|---|---|---|---|
| GET | `/` | Nej | Kontrollerar att API:et är igång |
| GET | `/health` | Nej | Visar att servern och modellen fungerar |
| GET | `/model-info` | Nej | Modelltyp, features, tillåtna värden och testresultat |
| POST | `/login` | Nej | Loggar in och returnerar en JWT-token |
| POST | `/predict` | **Ja** | Förutsägelse för en passagerare (JSON-objekt) eller flera (JSON-lista) |

## Inloggning (JWT)

`/predict` kräver en giltig token. Hämta den först via `/login`.
Användarna är hårdkodade i `app.py` (ingen databas):

| Användarnamn | Lösenord |
|---|---|
| `larare` | `test456` |
| `Sara` | `hemligt123` |

Lösenorden sparas som hash i koden. Token gäller i 1 timme.

**1. Logga in:**

```bash
curl --request POST \
  --url http://127.0.0.1:5000/login \
  --header 'Content-Type: application/json' \
  --data '{"username": "larare", "password": "test456"}'
```

Svar:

```json
{ "access_token": "eyJhbGciOiJIUzI1NiIs..." }
```

**2. Skicka med token** i headern `Authorization: Bearer <token>` vid anrop till `/predict`.

### Flera passagerare i samma anrop

Skicka en **lista** med passagerare i stället för ett objekt:

```json
[ { ...passagerare 1... }, { ...passagerare 2... } ]
```

Svar:

```json
{
  "predictions": [
    { "prediction": "satisfied", "probabilities": { "neutral or dissatisfied": 0.03, "satisfied": 0.97 } },
    { "prediction": "neutral or dissatisfied", "probabilities": { "neutral or dissatisfied": 0.95, "satisfied": 0.05 } }
  ]
}
```