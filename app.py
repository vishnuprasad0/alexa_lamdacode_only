import json
import os
import boto3
import jwt
import requests
from alexa.skills.smarthome import AlexaResponse


# ----------------------------
# AMAZON LWA (Account Linking)
# ----------------------------
CLIENT_ID = os.environ["LWA_CLIENT_ID"]
CLIENT_SECRET = os.environ["LWA_CLIENT_SECRET"]
iot = boto3.client('iot-data', region_name='ap-south-1')

# =====================================================================
# MAIN LAMBDA HANDLER
# =====================================================================
def lambda_handler(event, context):

    print("\nREQUEST:")
    print(json.dumps(event, indent=4))

    if "directive" not in event:
        return {"error": "Invalid Smart Home directive"}

    header = event["directive"]["header"]
    namespace = header["namespace"]
    name = header["name"]

    # 1. Account linking
    if namespace == "Alexa.Authorization" and name == "AcceptGrant":
        return handle_accept_grant(event)

    # 2. Discovery
    if namespace == "Alexa.Discovery" and name == "Discover":
        return handle_discovery(event)

    # 3. Power Controller
    if namespace == "Alexa.PowerController":
        return handle_power_controller(event)

    # 4. Fan Speed
    if namespace == "Alexa.RangeController":
        return handle_range_controller(event)

    # 5. Report State
    if namespace == "Alexa" and name == "ReportState":
        return handle_report_state(event)

    return {"error": "Unhandled Directive"}


# =====================================================================
# 1) ACCOUNT LINKING (AcceptGrant)
# =====================================================================
def handle_accept_grant(event):

    header = event["directive"]["header"]
    payload = event["directive"]["payload"]
    grant_code = payload["grant"]["code"]

    # Exchange grant → access token
    res = requests.post(
        "https://api.amazon.com/auth/o2/token",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data={
            "grant_type": "authorization_code",
            "code": grant_code,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
        }
    )

    print("\nLWA RESPONSE:")
    print(res.text)

    return {
        "event": {
            "header": {
                "namespace": "Alexa.Authorization",
                "name": "AcceptGrant.Response",
                "payloadVersion": "3",
                "messageId": header["messageId"]
            },
            "payload": {}
        }
    }


# =====================================================================
# 2) DISCOVERY (Devices)
# =====================================================================
# def handle_discovery(event):

#     print("\nDISCOVERY request:")
#     print(event)

#     adr = AlexaResponse(namespace="Alexa.Discovery", name="Discover.Response")

#     # Example devices
#     devices = [
#         {"id": "device_1", "name": "Bedroom Light", "category": "LIGHT"},
#         {"id": "device_2", "name": "Kitchen Light", "category": "LIGHT"},
#         {"id": "device_3", "name": "Kitchen Light", "category": "LIGHT"},
#         {"id": "device_4", "name": "Bedroom Light", "category": "LIGHT"},
#         ]
    

#     for d in devices:

#         caps = []

#         # Base Alexa interface
#         caps.append(adr.create_payload_endpoint_capability())

#         # PowerController
#         caps.append(
#             adr.create_payload_endpoint_capability(
#                 interface="Alexa.PowerController",
#                 supported=[{"name": "powerState"}],
#                 retrievable=True
#             )
#         )

#         # Fan capability only for fans
#         if d["category"] == "FAN":
#             caps.append(
#                 adr.create_payload_endpoint_capability(
#                     interface="Alexa.RangeController",
#                     instance="Fan.Speed",
#                     supported=[{"name": "rangeValue"}],
#                     retrievable=True,
#                     configuration={
#                         "supportedRange": {
#                             "minimumValue": 0,
#                             "maximumValue": 3,
#                             "precision": 1
#                         }
#                     }
#                 )
#             )

#         # EndpointHealth
#         caps.append(
#             adr.create_payload_endpoint_capability(
#                 interface="Alexa.EndpointHealth",
#                 supported=[{"name": "connectivity"}],
#                 retrievable=True
#             )
#         )

#         # Add Endpoint
#         adr.add_payload_endpoint(
#             friendly_name=d["name"],
#             endpoint_id=d["id"],
#             description="Test Device",
#             display_categories=[d["category"]],
#             manufacturer_name="Demo",
#             capabilities=caps,
#         )

#     response = adr.get()

#     print("\nDISCOVERY RESPONSE:")
#     print(json.dumps(response, indent=4))

#     return response
# def handle_discovery(event):

#     print("\nDISCOVERY REQUEST:")
#     print(event)

#     # ---------------------------------------------------
#     # 1) Extract JWT → decode username (jwtsub)
#     # ---------------------------------------------------
#     jwt_value = event['directive']['payload']['scope']['token']

#     decoded = jwt.decode(jwt_value, options={"verify_signature": False})
#     username = decoded['username']        # this is the jwtsub
#     print("Decoded username (jwtsub):", username)

#     # ---------------------------------------------------
#     # 2) Call your Node.js API to get rooms + devices
#     # ---------------------------------------------------
#     url = f"https://q388kp4h7b.execute-api.ap-south-1.amazonaws.com/v1/list/?user_name={username}&data_type=thing"
#     # url = f"https://q388kp4h7b.execute-api.ap-south-1.amazonaws.com/v1/list/?user_name=e1d30d1a-b0a1-701c-f424-5cb3656d6a2b&data_type=thing"

#     try:
#         res = requests.get(url, timeout=8)
#         api_data = res.json()
#         rooms = api_data.get("rooms", [])
#         print("\nROOM DEVICE DATA FROM API:", json.dumps(rooms, indent=4))

#     except Exception as e:
#         print("ERROR calling backend:", e)
#         rooms = []

#     adr = AlexaResponse(namespace="Alexa.Discovery", name="Discover.Response")

#     # ---------------------------------------------------
#     # 3) Convert API rooms to Alexa Endpoints
#     # ---------------------------------------------------
#     for room in rooms:
#         room_name = room["room_name"]
        
#         for device in room["devices"]:

#             dev_id = device["device_id"]
#             dev_name = device["device_name"]
#             dev_type = device["type"]
#             display_category = "LIGHT" if dev_type == "light" else "FAN" if dev_type == "fan" else "SWITCH"

#             caps = []

#             # Base Alexa Interface
#             caps.append(adr.create_payload_endpoint_capability())

#             # POWER Controller (All devices)
#             caps.append(
#                 adr.create_payload_endpoint_capability(
#                     interface="Alexa.PowerController",
#                     supported=[{"name": "powerState"}],
#                     retrievable=True
#                 )
#             )

#             # RangeController for FAN speed
#             if dev_type == "fan":
#                 caps.append(
#                     adr.create_payload_endpoint_capability(
#                         interface="Alexa.RangeController",
#                         instance="Fan.Speed",
#                         supported=[{"name": "rangeValue"}],
#                         retrievable=True,
#                         configuration={
#                             "supportedRange": {
#                                 "minimumValue": 0,
#                                 "maximumValue": 3,
#                                 "precision": 1
#                             }
#                         }
#                     )
#                 )

#             # EndpointHealth for connectivity
#             caps.append(
#                 adr.create_payload_endpoint_capability(
#                     interface="Alexa.EndpointHealth",
#                     supported=[{"name": "connectivity"}],
#                     retrievable=True
#                 )
#             )

#             # ---------------------------------------------------
#             # Add Alexa Endpoint
#             # ---------------------------------------------------
#             adr.add_payload_endpoint(
#                 friendly_name=f"{room_name} {dev_name}",
#                 endpoint_id=str(dev_id),
#                 description=f"{dev_type} device",
#                 display_categories=[display_category],
#                 manufacturer_name="Aizoteq",
#                 capabilities=caps,
#             )

#     response = adr.get()

#     print("\nDISCOVERY RESPONSE:")
#     print(json.dumps(response, indent=4))

#     return response
def handle_discovery(event):

    print("\nDISCOVERY REQUEST:")
    print(event)

    # ---------------------------------------------------
    # 1) Extract JWT → decode username (jwtsub)
    # ---------------------------------------------------
    jwt_value = event['directive']['payload']['scope']['token']

    decoded = jwt.decode(jwt_value, options={"verify_signature": False})
    username = decoded['username']        # this is the jwtsub
    print("Decoded username (jwtsub):", username)

    # ---------------------------------------------------
    # 2) Call your Node.js API to get rooms + devices
    # ---------------------------------------------------
    url = f"https://q388kp4h7b.execute-api.ap-south-1.amazonaws.com/v1/list/?user_name={username}&data_type=thing"

    try:
        res = requests.get(url, timeout=8)
        api_data = res.json()
        rooms = api_data.get("rooms", [])
        print("\nROOM DEVICE DATA FROM API:", json.dumps(rooms, indent=4))

    except Exception as e:
        print("ERROR calling backend:", e)
        rooms = []

    adr = AlexaResponse(namespace="Alexa.Discovery", name="Discover.Response")

    # ---------------------------------------------------
    # 3) Convert API rooms to Alexa Endpoints
    # ---------------------------------------------------
    for room in rooms:
        room_name = room.get("room_name", "Room")
        floor_name = room.get("floor_name", "Floor")     # <-- If API has floors
        home_name = room.get("home_name", "Home")        # <-- You can change default

        for device in room["devices"]:

            dev_id = device["device_id"]
            dev_name = device["device_name"]
            dev_type = device["type"]
             # ---------------------------------------------------
            # Display Category Mapping (FIXED + Bell Added)
            # ---------------------------------------------------
            dev_type = (device.get("type") or "").lower()

            if dev_type == "light":
                display_category = "LIGHT"
            elif dev_type == "fan":
                display_category = "FAN"
            elif dev_type == "bell":
                display_category = "DOORBELL"
            else:
                display_category = "SWITCH"

            caps = []

            # Base Alexa Interface
            caps.append(adr.create_payload_endpoint_capability())

            # POWER Controller (All devices)
            caps.append(
                adr.create_payload_endpoint_capability(
                    interface="Alexa.PowerController",
                    supported=[{"name": "powerState"}],
                    retrievable=True
                )
            )

            # RangeController for FAN speed
            if dev_type == "fan":
                caps.append(
                    adr.create_payload_endpoint_capability(
                        interface="Alexa.RangeController",
                        instance="Fan.Speed",
                        supported=[{"name": "rangeValue"}],
                        retrievable=True,
                        configuration={
                            "supportedRange": {
                                "minimumValue": 0,
                                "maximumValue": 3,
                                "precision": 1
                            }
                        }
                    )
                )

            # EndpointHealth for connectivity
            caps.append(
                adr.create_payload_endpoint_capability(
                    interface="Alexa.EndpointHealth",
                    supported=[{"name": "connectivity"}],
                    retrievable=True
                )
            )

            # ---------------------------------------------------
            # Add Alexa Endpoint (Now with additionalAttributes)
            # ---------------------------------------------------
            adr.add_payload_endpoint(
                friendly_name=f"{room_name} {dev_name}",
                endpoint_id=str(dev_id),
                description=f"{dev_type} device",
                display_categories=[display_category],
                manufacturer_name="Aizoteq",
                capabilities=caps,
                additionalAttributes={
                    "manufacturer": "Aizoteq",
                    "model": dev_type,
                    "room": room_name,
                    "floor": floor_name,
                    "home": home_name
                }
            )

    response = adr.get()

    print("\nDISCOVERY RESPONSE:")
    print(json.dumps(response, indent=4))

    return response

# =====================================================================
# 3) POWER CONTROLLER (On / Off)
# =====================================================================
# def handle_power_controller(event):

#     directive = event["directive"]
#     header = directive["header"]
#     endpoint = directive["endpoint"]

#     endpoint_id = endpoint["endpointId"]
#     token = endpoint["scope"]["token"]

#     value = "ON" if header["name"] == "TurnOn" else "OFF"

#     apcr = AlexaResponse(
#         endpoint_id=endpoint_id,
#         correlation_token=header["correlationToken"],
#         token=token
#     )

#     apcr.add_context_property(
#         namespace="Alexa.PowerController",
#         name="powerState",
#         value=value
#     )

#     return apcr.get()
def handle_power_controller(event):

    print("\n==================== POWER CONTROLLER REQUEST ====================")
    print("Incoming Event:")
    print(json.dumps(event, indent=4))

    directive = event["directive"]
    header = directive["header"]
    endpoint = directive["endpoint"]

    endpoint_id = endpoint["endpointId"]
    token = endpoint["scope"]["token"]
    correlation_token = header.get("correlationToken")

    print(f"➡️ Endpoint ID       : {endpoint_id}")
    print(f"➡️ Alexa Command     : {header['name']}")
    print(f"➡️ Correlation Token : {correlation_token}")

    # Determine ON / OFF
    value = "ON" if header["name"] == "TurnOn" else "OFF"
    print(f"Requested Power State: {value}")

    # ------------------------------------------------------
    # Call IoT shadow update
    # ------------------------------------------------------
    print("Updating AWS IoT Shadow...")
    set_success = set_device_state(
        endpoint_id=endpoint_id,
        state="powerState",
        value=value
    )

    if not set_success:
        print("ERROR: IoT Shadow update failed!")
        error_resp = AlexaResponse(
            name="ErrorResponse",
            payload={
                "type": "ENDPOINT_UNREACHABLE",
                "message": "IoT update failed"
            }
        ).get()

        print("Sending Alexa Error Response:")
        print(json.dumps(error_resp, indent=4))
        return error_resp

    print("AWS IoT State Update Success!")

    # ------------------------------------------------------
    # Alexa Success Response
    # ------------------------------------------------------
    apcr = AlexaResponse(
        endpoint_id=endpoint_id,
        correlation_token=correlation_token,
        token=token
    )

    apcr.add_context_property(
        namespace="Alexa.PowerController",
        name="powerState",
        value=value
    )

    apcr.add_context_property(
        namespace="Alexa.EndpointHealth",
        name="connectivity",
        value={"value": "OK"}
    )

    response = apcr.get()

    print("Alexa PowerController SUCCESS RESPONSE:")
    print(json.dumps(response, indent=4))

    print("==================== POWER CONTROLLER DONE ====================\n")

    return response

# =====================================================================
# 4) RANGE CONTROLLER (Fan Speed)
# =====================================================================
# def handle_range_controller(event):

#     directive = event["directive"]
#     header = directive["header"]
#     payload = directive["payload"]
#     endpoint = directive["endpoint"]

#     endpoint_id = endpoint["endpointId"]
#     token = endpoint["scope"]["token"]

#     if header["name"] == "SetRangeValue":
#         speed = payload["rangeValue"]
#     else:
#         speed = payload["rangeValueDelta"]

#     apcr = AlexaResponse(
#         endpoint_id=endpoint_id,
#         correlation_token=header["correlationToken"],
#         token=token
#     )

#     apcr.add_context_property(
#         namespace="Alexa.RangeController",
#         instance="Fan.Speed",
#         name="rangeValue",
#         value=speed
#     )

#     return apcr.get()

def handle_range_controller(event):

    directive = event["directive"]
    header = directive["header"]
    payload = directive["payload"]
    endpoint = directive["endpoint"]

    endpoint_id = endpoint["endpointId"]
    token = endpoint["scope"]["token"]
    correlation_token = header["correlationToken"]

    name = header["name"]  # SetRangeValue or AdjustRangeValue

    # -------------------------------------------------------
    # Extract speed from Alexa request
    # -------------------------------------------------------
    if name == "SetRangeValue":
        speed = payload["rangeValue"]
        state_type = "rangeValue"
    else:
        speed = payload["rangeValueDelta"]
        state_type = "AdjustRangeValue"

    # -------------------------------------------------------
    # Send new value to AWS IoT device shadow
    # -------------------------------------------------------
    success = set_device_state(
        endpoint_id=endpoint_id,
        state=state_type,
        value=speed
    )

    if not success:
        return AlexaResponse(
            name="ErrorResponse",
            payload={"type": "ENDPOINT_UNREACHABLE", "message": "Unable to update IoT device"}
        ).get()

    # -------------------------------------------------------
    # Alexa Acknowledgement
    # -------------------------------------------------------
    apcr = AlexaResponse(
        endpoint_id=endpoint_id,
        correlation_token=correlation_token,
        token=token
    )

    apcr.add_context_property(
        namespace="Alexa.RangeController",
        instance="Fan.Speed",
        name="rangeValue",
        value=speed
    )

    apcr.add_context_property(
        namespace="Alexa.EndpointHealth",
        name="connectivity",
        value={"value": "OK"}
    )

    return apcr.get()

# =====================================================================
# 5) STATE REPORT
# =====================================================================
# def handle_report_state(event):

#     directive = event["directive"]
#     endpoint = directive["endpoint"]

#     endpoint_id = endpoint["endpointId"]
#     token = endpoint["scope"]["token"]

#     apcr = AlexaResponse(
#         namespace="Alexa",
#         name="StateReport",
#         endpoint_id=endpoint_id,
#         correlation_token=directive["header"]["correlationToken"],
#         token=token
#     )

#     apcr.add_context_property(
#         namespace="Alexa.PowerController",
#         name="powerState",
#         value="ON"
#     )

#     if endpoint_id == "device_3":
#         apcr.add_context_property(
#             namespace="Alexa.RangeController",
#             instance="Fan.Speed",
#             name="rangeValue",
#             value=2
#         )

#     return apcr.get()
def handle_report_state(event):

    directive = event["directive"]
    endpoint = directive["endpoint"]
    endpoint_id = endpoint["endpointId"]
    token = endpoint["scope"]["token"]
    correlation_token = directive["header"]["correlationToken"]

    # ----------------------------------------------
    # Parse thing + circuit from endpoint_id
    # Example: C82B962FEBAD_7
    # ----------------------------------------------
    thingName, c = endpoint_id.split("_")

    try:
        # Read IoT Shadow
        response = iot.get_thing_shadow(thingName=thingName)
        jsonState = json.loads(response["payload"].read())
        desired = jsonState["state"]["desired"]

        stateValue = desired.get("s" + c, "0")
        speedValue = desired.get("v" + c, "0")

        # Convert MQTT state to Alexa format
        powerState = "ON" if stateValue == "1" else "OFF"

        if speedValue == "0":
            rangeValue = 0
        elif speedValue == "45":
            rangeValue = 1
        elif speedValue == "60":
            rangeValue = 2
        elif speedValue == "100":
            rangeValue = 3
        else:
            rangeValue = 0

    except Exception as e:
        print("ERROR reading shadow:", e)
        return AlexaResponse(
            name="ErrorResponse",
            payload={"type": "ENDPOINT_UNREACHABLE", "message": "Shadow unavailable"}
        ).get()

    # ----------------------------------------------
    # Build StateReport response
    # ----------------------------------------------
    apcr = AlexaResponse(
        namespace="Alexa",
        name="StateReport",
        endpoint_id=endpoint_id,
        correlation_token=correlation_token,
        token=token
    )

    apcr.add_context_property(
        namespace="Alexa.PowerController",
        name="powerState",
        value=powerState,
        uncertainty_in_milliseconds=50
    )

    # Only add fan speed if this device is FAN
    apcr.add_context_property(
        namespace="Alexa.RangeController",
        instance="Fan.Speed",
        name="rangeValue",
        value=rangeValue,
        uncertainty_in_milliseconds=100
    )

    apcr.add_context_property(
        namespace="Alexa.EndpointHealth",
        name="connectivity",
        value={"value": "OK"},
        uncertainty_in_milliseconds=0
    )

    return apcr.get()


def set_device_state(endpoint_id, state, value):

    device_id = endpoint_id.split("_")
    thingName = device_id[0]
    c = device_id[1]  # relay/device index

    # ------------------------------------------------
    # Determine p1 value based on command type
    # ------------------------------------------------
    if state == "powerState":
        if value == "ON":
            p1 = 1
        else:
            p1 = 0

    elif state == "rangeValue":
        # Fan speed mapping
        fan_speed_map = {
            0.0: 0,
            1.0: 25,
            2.0: 50,
            3.0: 75,
            4.0: 100
        }
        p1 = fan_speed_map.get(value, 0)

    elif state == "AdjustRangeValue":
        try:
            response = iot.get_thing_shadow(thingName=thingName)
            jsonState = json.loads(response["payload"].read())
            desired = jsonState["state"]["desired"]
            current_v = int(desired.get("p1", 0))
        except:
            current_v = 0

        adjust_step = 25

        if value == +1:
            p1 = min(current_v + adjust_step, 100)
        elif value == -1:
            p1 = max(current_v - adjust_step, 0)
        else:
            p1 = current_v

    else:
        return False

    # Special check → Gate motor device
    if "gate" in endpoint_id.lower():
        p1 = 150

    # ------------------------------------------------
    # Build new IoT Shadow MQTT control command
    # ------------------------------------------------
    payload = {
        "state": {
            "desired": {
                "command": "control",
                "d": c,
                "p1": p1
            }
        }
    }

    print(" Sending MQTT payload:", payload)

    # ------------------------------------------------
    # Publish to AWS IoT
    # ------------------------------------------------
    try:
        iot.publish(
            topic=f"$aws/things/{thingName}",
            qos=0,
            payload=json.dumps(payload).encode()
        )
        return True
    except Exception as e:
        print("ERROR publishing to IoT:", e)
        return False
