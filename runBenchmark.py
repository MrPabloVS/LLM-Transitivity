import os
import json
import argparse
import requests
from dotenv import load_dotenv
from pathlib import Path
from datetime import datetime
import time

#-------------------------------------------------------------------------------------------------------------------

# PARSER
p = argparse.ArgumentParser() 
p.add_argument("promptFile") 
p.add_argument("--system", default="zeroShot")
p.add_argument("--model", default="openai/gpt-4o-mini")
args = p.parse_args()

# PROYECT DIRS
PROJECT_ROOT = Path(__file__).resolve().parent
SYSTEM_PROMPTS_DIR = PROJECT_ROOT / "prompts" / "systemPrompts"
USER_PROMPTS_DIR = PROJECT_ROOT / "prompts" / "userPrompts"
modelName = args.model.replace("/", "_")
OUT_DIR = PROJECT_ROOT / "data" / args.system / modelName / args.promptFile
OUT_DIR.mkdir(parents=True, exist_ok=True)

# LOAD API KEY
load_dotenv()
apiKey = os.getenv("OPENROUTER_API_KEY")
if not apiKey:
    raise ValueError("Set OPENROUTER_API_KEY before running this script.")

# LOAD PROMPTS
with open( USER_PROMPTS_DIR / f"{args.promptFile}.json", encoding="utf-8") as file: 
    promts = json.load(file)
    #print(promts)

with open( SYSTEM_PROMPTS_DIR / f"{args.system}.json", encoding="utf-8") as file: 
    systemPrompt = json.load(file)
    #print(systemPromt)

# CREATE LOG
date = datetime.now().strftime("%Y-%m-%d_%H-%M")
log = PROJECT_ROOT / "logs" / f"{args.promptFile}_{modelName}_{date}.json"
results = []

#-------------------------------------------------------------------------------------------------------------------

#* Input
URL = "https://openrouter.ai/api/v1/chat/completions"
headers = {"Authorization": f"Bearer {apiKey}"}
tIndex = 0 #? indice es temporal para no sobre escribir nombres, pensar bien nombre o armar indice con enumerate

def call_api(input, retries=10): #reintentos hardcodeados
    r = None
    for i in range(retries):
        try:
            r = requests.post(URL, headers=headers, json=input, timeout=120)
            if r.status_code == 200 and "choices" in r.json():
                return r
        except requests.exceptions.RequestException as e:
            print(f"Intento {i + 1} falló: {e}")
        time.sleep(2 ** i)  #? espera exponencial
    if r is None:
        raise RuntimeError(f"Falló tras {retries} intentos")
    return r  


for p in promts:
    r = call_api({
        "model": args.model,
        "messages": [
            {"role": "system", "content": systemPrompt[0]},
            {"role": "user", "content": p[2]}
        ]
    })

    #*Error handler
    data_r = r.json()
    if r.status_code != 200 or "choices" not in data_r:
        print("Status:", r.status_code)
        print("Prompt id:", p[1])
        print(data_r)
        continue  

#* Output
    answer = data_r["choices"][0]["message"]["content"]
    data = {
                    "userPrompt": p[2],
                    "system_prompt": systemPrompt[0],
                    "model": args.model,
                    "id": p[1],

                        "tags":{
                             "frecuency": p[3], # Tiempo verbal y frecuencia en el nombre de archivo
                             "verbal time": p[4],
                             "conectors": p[5],
                             "validity": p[6],
                             "canonic": p[7],
                             "use/men": p[8],
                             "modal": p[9],
                        },

                    "responses": answer
                }
    
    tIndex = tIndex + 1 #?
    #outFile = OUT_DIR / f"{modelName}_{p[1]}_{p[0]}.json" #! Pensar una convencion de nombramiento exhaustiva
    outFile = OUT_DIR / f"{modelName}_{tIndex}_{p[0]}_{p[3]}_{p[4]}.json" #? Borrar con tIndex
    with open(outFile, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    results.append(data_r)
    with open(log, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=4, ensure_ascii=False)

print("Finished calls", flush=True)