import json, math
from pathlib import Path
from django.http import JsonResponse,HttpResponse
from django.views.decorators.csrf import csrf_exempt
from .service import build_plan
from .routing import RoutingError

@csrf_exempt
def plan(request):
    if request.method!="POST": return JsonResponse({"error":"Use POST."},status=405)
    try:
        payload=json.loads(request.body)
        if not isinstance(payload,dict): raise ValueError("JSON object required.")
        start,finish=payload.get("start"),payload.get("finish")
        if not all(isinstance(x,str) and 0<len(x.strip())<=250 for x in (start,finish)):
            raise ValueError("Provide nonempty start and finish US locations.")
        initial=payload.get("initial_fuel_gallons",0)
        if isinstance(initial,bool) or not isinstance(initial,(int,float)) or not math.isfinite(initial) or not 0<=initial<=50:
            raise ValueError("initial_fuel_gallons must be a number from 0 to 50.")
        return JsonResponse(build_plan(start.strip(),finish.strip(),initial))
    except (ValueError,TypeError) as e: return JsonResponse({"error":str(e)},status=400)
    except FileNotFoundError as e: return JsonResponse({"error":str(e)},status=503)
    except RoutingError as e: return JsonResponse({"error":str(e)},status=502)

def home(request):
    return HttpResponse((Path(__file__).parent/"map.html").read_text(encoding="utf-8"))
