// Sample recordings with placeholders. Run `python demo/record_demo.py` to create your own demo/recordings.js.
window.RECORDINGS = [
 {
  "id": "approved",
  "title": "Approved: conference speaker trip",
  "request": "Hi, I'm Alex from the Berlin office. Please book me a trip to Munich for the Contoso Partner Summit, where I'm a speaker. I want to fly out on 2026-12-14 and come back on 2026-12-16. My budget is EUR 1,200.",
  "recorded_at": "2026-01-01T00:00:00+00:00",
  "policy_decision": "APPROVED",
  "final_answer": "Hi Alex,\n\nYour trip to Munich for the Contoso Partner Summit is approved! Per our policy, flights should be economy class with a max round-trip cost of €450, and hotels should be no more than €180 per night. Preferred airlines are Lufthansa, Austrian Airlines, or Swiss, but since Eurowings offers significant savings, it’s allowed here.\n\nHere’s the recommended itinerary:\n\n**Best Value Package:**\n- Flights: Eurowings BER 09:30 → MUC 10:35 (€99) and MUC 20:15 → BER 21:20 (€89)\n- Hotel: Hotel Messe Riem, 2 nights at €165/night (€330)\n- **Total cost: €518** (well within your €1,200 budget)\n\nIf you prefer flying with Lufthansa, I can book that option too, but it will cost around €698 total.\n\nLet me know which option you prefer, and I’ll get everything booked!\n\nBest,  \n[Your Name]",
  "duration_ms": 33981,
  "trace": [
   {
    "t_ms": 0,
    "from": "user",
    "to": "coordinator",
    "kind": "request",
    "title": "POST /trip",
    "detail": "Hi, I'm Alex from the Berlin office. Please book me a trip to Munich for the Contoso Partner Summit, where I'm a speaker. I want to fly out on 2026-12-14 and come back on 2026-12-16. My budget is EUR 1,200."
   },
   {
    "t_ms": 1,
    "from": "coordinator",
    "to": null,
    "kind": "node",
    "title": "Node extract_trip: LLM structured output (Foundry model)",
    "detail": null
   },
   {
    "t_ms": 1043,
    "from": "coordinator",
    "to": null,
    "kind": "state",
    "title": "TripRequest extracted",
    "detail": {
     "traveler": "Alex",
     "origin_city": "Berlin",
     "destination_city": "Munich",
     "departure_date": "2026-12-14",
     "return_date": "2026-12-16",
     "purpose": "Contoso Partner Summit, speaker",
     "budget_eur": 1200
    }
   },
   {
    "t_ms": 1044,
    "from": "coordinator",
    "to": null,
    "kind": "node",
    "title": "Node check_policy: ask the Policy agent over A2A",
    "detail": null
   },
   {
    "t_ms": 1044,
    "from": "coordinator",
    "to": "policy",
    "kind": "request",
    "title": "GET Agent Card",
    "detail": {
     "url": "https://YOUR-FOUNDRY-RESOURCE.services.ai.azure.com/api/projects/YOUR-FOUNDRY-PROJECT/agents/travel-policy-agent-iq/endpoint/protocols/a2a/agentCard/v1.0",
     "auth": "Entra ID token for https://ai.azure.com/.default (managed identity)"
    }
   },
   {
    "t_ms": 1957,
    "from": "policy",
    "to": "coordinator",
    "kind": "response",
    "title": "Agent Card: travel-policy-agent-iq",
    "detail": {
     "name": "travel-policy-agent-iq",
     "description": "Checks business trip requests against the Contoso corporate travel policy and returns APPROVED, APPROVED_WITH_CONDITIONS or REJECTED with budget constraints.",
     "supportedInterfaces": [
      {
       "url": "https://YOUR-FOUNDRY-RESOURCE.services.ai.azure.com/api/projects/YOUR-FOUNDRY-PROJECT/agents/travel-policy-agent-iq/endpoint/protocols/a2a",
       "protocolBinding": "JSONRPC",
       "protocolVersion": "1.0"
      },
      {
       "url": "https://YOUR-FOUNDRY-RESOURCE.services.ai.azure.com/api/projects/YOUR-FOUNDRY-PROJECT/agents/travel-policy-agent-iq/endpoint/protocols/a2a",
       "protocolBinding": "JSONRPC",
       "protocolVersion": "0.3"
      },
      {
       "url": "https://YOUR-FOUNDRY-RESOURCE.services.ai.azure.com/api/projects/YOUR-FOUNDRY-PROJECT/agents/travel-policy-agent-iq/endpoint/protocols/a2a",
       "protocolBinding": "HTTP+JSON",
       "protocolVersion": "0.3"
      }
     ],
     "version": "1.0",
     "capabilities": {
      "streaming": false,
      "pushNotifications": false,
      "extensions": [
       {
        "uri": "https://ai.azure.com/a2a/extensions/citations/v1"
       },
       {
        "uri": "https://ai.azure.com/a2a/extensions/mcp-approval-request/v1"
       }
      ],
      "extendedAgentCard": false
     },
     "defaultInputModes": [
      "text"
     ],
     "defaultOutputModes": [
      "text"
     ],
     "skills": [
      {
       "id": "check_travel_policy",
       "name": "Check travel policy",
       "description": "Validates a trip (purpose, dates, destination, budget) against company policy.",
       "tags": [
        "policy",
        "compliance",
        "travel"
       ],
       "examples": [
        "Can I fly Berlin to Munich on Nov 27-28 for DevFest with a EUR 1,200 budget?"
       ]
      }
     ]
    }
   },
   {
    "t_ms": 1957,
    "from": "coordinator",
    "to": "policy",
    "kind": "request",
    "title": "SendMessage (JSONRPC)",
    "detail": "Request date: 2026-12-05\nDays between request and departure: 9\nTrip request: {\"traveler\":\"Alex\",\"origin_city\":\"Berlin\",\"destination_city\":\"Munich\",\"departure_date\":\"2026-12-14\",\"return_date\":\"2026-12-16\",\"purpose\":\"Contoso Partner Summit, speaker\",\"budget_eur\":1200}\nIs this trip allowed and under which constraints?"
   },
   {
    "t_ms": 7040,
    "from": "policy",
    "to": "coordinator",
    "kind": "response",
    "title": "Task COMPLETED",
    "detail": {
     "task_id": "resp_0fae90f3f0d30456006b13c788ff048190b59f540055b1891e",
     "context_id": "ctxt_493518512e0d477f93a158627006af32"
    }
   },
   {
    "t_ms": 7040,
    "from": "policy",
    "to": "coordinator",
    "kind": "artifact",
    "title": "Artifact",
    "detail": "DECISION: APPROVED\nCONSTRAINTS:\n- max_flight_round_trip_eur: 450\n- flight_cabin_class: economy\n- max_hotel_nightly_rate_eur: 180\n- preferred_airlines: Lufthansa, Austrian Airlines, Swiss\nCONDITIONS:\n- none\nREASONING:\nThe trip is for a valid purpose as a speaker at a Contoso Partner Summit. The request is made 9 days in advance, which meets the advance booking requirement. Flight must be economy class for this short trip with a maximum round-trip flight cost of EUR 450, and the hotel in Munich has a max nightly rate of EUR 180, with preferred airlines Lufthansa, Austrian Airlines, and Swiss【4:0†source】."
   },
   {
    "t_ms": 7041,
    "from": "coordinator",
    "to": null,
    "kind": "route",
    "title": "Conditional edge: DECISION=APPROVED -> find_options",
    "detail": null
   },
   {
    "t_ms": 7041,
    "from": "coordinator",
    "to": null,
    "kind": "node",
    "title": "Node find_options: ask the Booking agent over A2A",
    "detail": null
   },
   {
    "t_ms": 7041,
    "from": "coordinator",
    "to": "booking",
    "kind": "request",
    "title": "GET Agent Card",
    "detail": {
     "url": "https://europe-west4-aiplatform.googleapis.com/v1beta1/projects/YOUR_GCP_PROJECT_ID/locations/europe-west4/reasoningEngines/YOUR_AGENT_ENGINE_ID/a2a/v1/card",
     "auth": "Google access token from Workload Identity Federation (Azure managed identity)"
    }
   },
   {
    "t_ms": 7187,
    "from": "coordinator",
    "to": null,
    "kind": "auth",
    "title": "Workload Identity Federation: Entra ID token exchanged at Google STS",
    "detail": {
     "provider": "projects/YOUR_GCP_PROJECT_NUMBER/locations/global/workloadIdentityPools/azure-pool/providers/entra",
     "entra_audience": "api://YOUR_ENTRA_APP_CLIENT_ID"
    }
   },
   {
    "t_ms": 7420,
    "from": "booking",
    "to": "coordinator",
    "kind": "response",
    "title": "Agent Card: Contoso Booking Agent",
    "detail": {
     "name": "Contoso Booking Agent",
     "description": "Finds flights and hotels for business trips that fit the budget and the travel-policy constraints it is given.",
     "supportedInterfaces": [
      {
       "url": "https://europe-west4-aiplatform.googleapis.com/v1beta1/projects/YOUR_GCP_PROJECT_ID/locations/europe-west4/reasoningEngines/YOUR_AGENT_ENGINE_ID/a2a",
       "protocolBinding": "HTTP+JSON",
       "protocolVersion": "1.0"
      }
     ],
     "version": "1.0.0",
     "capabilities": {
      "streaming": false,
      "extendedAgentCard": true
     },
     "defaultInputModes": [
      "text/plain"
     ],
     "defaultOutputModes": [
      "application/json"
     ],
     "skills": [
      {
       "id": "find_trip_options",
       "name": "Find trip options",
       "description": "Searches flights and hotels that respect cabin class, price caps and preferred airlines.",
       "tags": [
        "travel",
        "booking",
        "flights",
        "hotels"
       ],
       "examples": [
        "Find BER-MUC economy flights on 2026-12-14/16 and a hotel under EUR 180 per night."
       ],
       "inputModes": [
        "text/plain"
       ],
       "outputModes": [
        "text/plain"
       ]
      }
     ]
    }
   },
   {
    "t_ms": 7420,
    "from": "coordinator",
    "to": "booking",
    "kind": "request",
    "title": "SendMessage (HTTP+JSON)",
    "detail": "Trip request: {\"traveler\":\"Alex\",\"origin_city\":\"Berlin\",\"destination_city\":\"Munich\",\"departure_date\":\"2026-12-14\",\"return_date\":\"2026-12-16\",\"purpose\":\"Contoso Partner Summit, speaker\",\"budget_eur\":1200}\n\nTravel policy result:\nDECISION: APPROVED\nCONSTRAINTS:\n- max_flight_round_trip_eur: 450\n- flight_cabin_class: economy\n- max_hotel_nightly_rate_eur: 180\n- preferred_airlines: Lufthansa, Austrian Airlines, Swiss\nCONDITIONS:\n- none\nREASONING:\nThe trip is for a valid purpose as a speaker at a Contoso Partner Summit. The request is made 9 days in advance, which meets the advance booking requirement. Flight must be economy class for this short trip with a maximum round-trip flight cost of EUR 450, and the hotel in Munich has a max nightly rate of EUR 180, with preferred airlines Lufthansa, Austrian Airlines, and Swiss【4:0†source】.\n\nFind flights and a hotel that respect these constraints."
   },
   {
    "t_ms": 31237,
    "from": "booking",
    "to": "coordinator",
    "kind": "response",
    "title": "Task COMPLETED",
    "detail": {
     "task_id": "1518a0b5-af1f-4e7b-aecb-027acd99d1e1",
     "context_id": "ddbb510c-f01d-4754-bf29-2c43639f06a2"
    }
   },
   {
    "t_ms": 31237,
    "from": "booking",
    "to": "coordinator",
    "kind": "artifact",
    "title": "Artifact",
    "detail": "Here is the travel proposal for your trip to Munich from December 14 to December 16, 2026. \n\nBoth proposed packages comply with your travel policy:\n* **Max flight round-trip:** €450 (Economy)\n* **Max hotel nightly rate:** €180\n\n*Note: Per travel policy, the non-preferred airline (Eurowings) is recommended because it is more than €75 cheaper than the preferred airline (Lufthansa).*\n\n### 🏆 Recommended Package (Best Value)\nThis option utilizes Eurowings flights due to a significant price difference (> €75 savings compared to Lufthansa) and places you at the hotel closest to the venue.\n\n* **Outbound Flight:** Eurowings (EW8002) | Departure: BER 09:30 → Arrival: MUC 10:35 | **€99**\n* **Return Flight:** Eurowings (EW8003) | Departure: MUC 20:15 → Arrival: BER 21:20 | **€89**\n* **Hotel:** Hotel Messe Riem (0.8 km to venue) | Rating: 4.2 | 2 nights at €165/night | **€330**\n* **Total Flight Cost:** €188\n* **Total Package Cost:** **€518**\n* **Budget Check:** **Fits within budget** (Leaves €682 remaining)\n\n---\n\n### ℹ️ Alternative Package (Preferred Airline)\nThis option uses your preferred airline, Lufthansa, and the same hotel near the venue.\n\n* **Outbound Flight:** Lufthansa (LH2009) | Departure: BER 07:00 → Arrival: MUC 08:05 | **€189**\n* **Return Flight:** Lufthansa (LH2010) | Departure: MUC 18:30 → Arrival: BER 19:35 | **€179**\n* **Hotel:** Hotel Messe Riem (0.8 km to venue) | Rating: 4.2 | 2 nights at €165/night | **€330**\n* **Total Flight Cost:** €368\n* **Total Package Cost:** **€698**\n* **Budget Check:** **Fits within budget** (Leaves €502 remaining)"
   },
   {
    "t_ms": 31238,
    "from": "coordinator",
    "to": null,
    "kind": "node",
    "title": "Node compose_answer: LLM writes the reply (Foundry model)",
    "detail": null
   },
   {
    "t_ms": 33981,
    "from": "coordinator",
    "to": "user",
    "kind": "response",
    "title": "Final answer",
    "detail": "Hi Alex,\n\nYour trip to Munich for the Contoso Partner Summit is approved! Per our policy, flights should be economy class with a max round-trip cost of €450, and hotels should be no more than €180 per night. Preferred airlines are Lufthansa, Austrian Airlines, or Swiss, but since Eurowings offers significant savings, it’s allowed here.\n\nHere’s the recommended itinerary:\n\n**Best Value Package:**\n- Flights: Eurowings BER 09:30 → MUC 10:35 (€99) and MUC 20:15 → BER 21:20 (€89)\n- Hotel: Hotel Messe Riem, 2 nights at €165/night (€330)\n- **Total cost: €518** (well within your €1,200 budget)\n\nIf you prefer flying with Lufthansa, I can book that option too, but it will cost around €698 total.\n\nLet me know which option you prefer, and I’ll get everything booked!\n\nBest,  \n[Your Name]"
   }
  ]
 },
 {
  "id": "conditions",
  "title": "Approved with conditions: short notice",
  "request": "I'm Lukas from Vienna. I have a customer meeting in Munich and need to fly out on 2026-12-02 and return on 2026-12-03. Budget EUR 800.",
  "recorded_at": "2026-01-01T00:00:00+00:00",
  "policy_decision": "APPROVED_WITH_CONDITIONS",
  "final_answer": "Hi Lukas,\n\nYour trip from Vienna to Munich for the customer meeting on 2026-12-02 is **approved with conditions**. Since this request was made less than 7 days before departure, please get your manager’s approval before booking.\n\nFlights must be economy class with a max round-trip fare of €450, and hotel nightly rates can’t exceed €180. Preferred airlines are Lufthansa, Austrian Airlines, or Swiss.\n\nCurrently, we only have the outbound flight and hotel options available:\n\n**Recommended option:**\n\n- Flight: Austrian Airlines OS111, VIE to MUC, 06:50–07:55, Economy, €175  \n- Hotel: Hotel Messe Riem, 4.2 stars, €165 per night  \n- **Total estimated cost:** €340 (excluding return trip)\n\nThis leaves ample budget for your return leg (which you may arrange separately if needed).\n\nPlease confirm once you have manager approval, and we’ll assist with the booking!\n\nBest,  \n[Your Travel Team]",
  "duration_ms": 34600,
  "trace": [
   {
    "t_ms": 0,
    "from": "user",
    "to": "coordinator",
    "kind": "request",
    "title": "POST /trip",
    "detail": "I'm Lukas from Vienna. I have a customer meeting in Munich and need to fly out on 2026-12-02 and return on 2026-12-03. Budget EUR 800."
   },
   {
    "t_ms": 2,
    "from": "coordinator",
    "to": null,
    "kind": "node",
    "title": "Node extract_trip: LLM structured output (Foundry model)",
    "detail": null
   },
   {
    "t_ms": 1105,
    "from": "coordinator",
    "to": null,
    "kind": "state",
    "title": "TripRequest extracted",
    "detail": {
     "traveler": "Lukas",
     "origin_city": "Vienna",
     "destination_city": "Munich",
     "departure_date": "2026-12-02",
     "return_date": "2026-12-03",
     "purpose": "customer meeting",
     "budget_eur": 800
    }
   },
   {
    "t_ms": 1106,
    "from": "coordinator",
    "to": null,
    "kind": "node",
    "title": "Node check_policy: ask the Policy agent over A2A",
    "detail": null
   },
   {
    "t_ms": 1106,
    "from": "coordinator",
    "to": "policy",
    "kind": "request",
    "title": "GET Agent Card",
    "detail": {
     "url": "https://YOUR-FOUNDRY-RESOURCE.services.ai.azure.com/api/projects/YOUR-FOUNDRY-PROJECT/agents/travel-policy-agent-iq/endpoint/protocols/a2a/agentCard/v1.0",
     "auth": "Entra ID token for https://ai.azure.com/.default (managed identity)"
    }
   },
   {
    "t_ms": 1197,
    "from": "policy",
    "to": "coordinator",
    "kind": "response",
    "title": "Agent Card: travel-policy-agent-iq",
    "detail": {
     "name": "travel-policy-agent-iq",
     "description": "Checks business trip requests against the Contoso corporate travel policy and returns APPROVED, APPROVED_WITH_CONDITIONS or REJECTED with budget constraints.",
     "supportedInterfaces": [
      {
       "url": "https://YOUR-FOUNDRY-RESOURCE.services.ai.azure.com/api/projects/YOUR-FOUNDRY-PROJECT/agents/travel-policy-agent-iq/endpoint/protocols/a2a",
       "protocolBinding": "JSONRPC",
       "protocolVersion": "1.0"
      },
      {
       "url": "https://YOUR-FOUNDRY-RESOURCE.services.ai.azure.com/api/projects/YOUR-FOUNDRY-PROJECT/agents/travel-policy-agent-iq/endpoint/protocols/a2a",
       "protocolBinding": "JSONRPC",
       "protocolVersion": "0.3"
      },
      {
       "url": "https://YOUR-FOUNDRY-RESOURCE.services.ai.azure.com/api/projects/YOUR-FOUNDRY-PROJECT/agents/travel-policy-agent-iq/endpoint/protocols/a2a",
       "protocolBinding": "HTTP+JSON",
       "protocolVersion": "0.3"
      }
     ],
     "version": "1.0",
     "capabilities": {
      "streaming": false,
      "pushNotifications": false,
      "extensions": [
       {
        "uri": "https://ai.azure.com/a2a/extensions/citations/v1"
       },
       {
        "uri": "https://ai.azure.com/a2a/extensions/mcp-approval-request/v1"
       }
      ],
      "extendedAgentCard": false
     },
     "defaultInputModes": [
      "text"
     ],
     "defaultOutputModes": [
      "text"
     ],
     "skills": [
      {
       "id": "check_travel_policy",
       "name": "Check travel policy",
       "description": "Validates a trip (purpose, dates, destination, budget) against company policy.",
       "tags": [
        "policy",
        "compliance",
        "travel"
       ],
       "examples": [
        "Can I fly Berlin to Munich on Nov 27-28 for DevFest with a EUR 1,200 budget?"
       ]
      }
     ]
    }
   },
   {
    "t_ms": 1197,
    "from": "coordinator",
    "to": "policy",
    "kind": "request",
    "title": "SendMessage (JSONRPC)",
    "detail": "Request date: 2026-12-05\nDays between request and departure: -3\nTrip request: {\"traveler\":\"Lukas\",\"origin_city\":\"Vienna\",\"destination_city\":\"Munich\",\"departure_date\":\"2026-12-02\",\"return_date\":\"2026-12-03\",\"purpose\":\"customer meeting\",\"budget_eur\":800}\nIs this trip allowed and under which constraints?"
   },
   {
    "t_ms": 5806,
    "from": "policy",
    "to": "coordinator",
    "kind": "response",
    "title": "Task COMPLETED",
    "detail": {
     "task_id": "resp_066acde516c4adf3006b13b9fdfa988190a634993355d3ca4d",
     "context_id": "ctxt_718f81af43924d49b0e3fa27f5a8fd5b"
    }
   },
   {
    "t_ms": 5806,
    "from": "policy",
    "to": "coordinator",
    "kind": "artifact",
    "title": "Artifact",
    "detail": "DECISION: APPROVED_WITH_CONDITIONS\nCONSTRAINTS:\n- max_flight_round_trip_eur: 450\n- flight_cabin_class: economy\n- max_hotel_nightly_rate_eur: 180\n- preferred_airlines: Lufthansa, Austrian Airlines, Swiss\nCONDITIONS:\n- traveler must obtain manager approval due to trip request being made fewer than 7 days before departure\nREASONING:\nThe trip purpose of \"customer meeting\" is an approved business purpose. However, the trip request was made only 3 days before departure, which requires manager approval and thus conditional approval. Flight class must be economy for flights under 6 hours, with a max fare of EUR 450 round trip. The maximum hotel nightly rate for Munich is EUR 180. Preferred airlines are Lufthansa, Austrian Airlines, and Swiss【4:0†source】【4:1†source】."
   },
   {
    "t_ms": 5807,
    "from": "coordinator",
    "to": null,
    "kind": "route",
    "title": "Conditional edge: DECISION=APPROVED_WITH_CONDITIONS -> find_options",
    "detail": null
   },
   {
    "t_ms": 5808,
    "from": "coordinator",
    "to": null,
    "kind": "node",
    "title": "Node find_options: ask the Booking agent over A2A",
    "detail": null
   },
   {
    "t_ms": 5808,
    "from": "coordinator",
    "to": "booking",
    "kind": "request",
    "title": "GET Agent Card",
    "detail": {
     "url": "https://europe-west4-aiplatform.googleapis.com/v1beta1/projects/YOUR_GCP_PROJECT_ID/locations/europe-west4/reasoningEngines/YOUR_AGENT_ENGINE_ID/a2a/v1/card",
     "auth": "Google access token from Workload Identity Federation (Azure managed identity)"
    }
   },
   {
    "t_ms": 6121,
    "from": "booking",
    "to": "coordinator",
    "kind": "response",
    "title": "Agent Card: Contoso Booking Agent",
    "detail": {
     "name": "Contoso Booking Agent",
     "description": "Finds flights and hotels for business trips that fit the budget and the travel-policy constraints it is given.",
     "supportedInterfaces": [
      {
       "url": "https://europe-west4-aiplatform.googleapis.com/v1beta1/projects/YOUR_GCP_PROJECT_ID/locations/europe-west4/reasoningEngines/YOUR_AGENT_ENGINE_ID/a2a",
       "protocolBinding": "HTTP+JSON",
       "protocolVersion": "1.0"
      }
     ],
     "version": "1.0.0",
     "capabilities": {
      "streaming": false,
      "extendedAgentCard": true
     },
     "defaultInputModes": [
      "text/plain"
     ],
     "defaultOutputModes": [
      "application/json"
     ],
     "skills": [
      {
       "id": "find_trip_options",
       "name": "Find trip options",
       "description": "Searches flights and hotels that respect cabin class, price caps and preferred airlines.",
       "tags": [
        "travel",
        "booking",
        "flights",
        "hotels"
       ],
       "examples": [
        "Find BER-MUC economy flights on 2026-12-14/16 and a hotel under EUR 180 per night."
       ],
       "inputModes": [
        "text/plain"
       ],
       "outputModes": [
        "text/plain"
       ]
      }
     ]
    }
   },
   {
    "t_ms": 6121,
    "from": "coordinator",
    "to": "booking",
    "kind": "request",
    "title": "SendMessage (HTTP+JSON)",
    "detail": "Trip request: {\"traveler\":\"Lukas\",\"origin_city\":\"Vienna\",\"destination_city\":\"Munich\",\"departure_date\":\"2026-12-02\",\"return_date\":\"2026-12-03\",\"purpose\":\"customer meeting\",\"budget_eur\":800}\n\nTravel policy result:\nDECISION: APPROVED_WITH_CONDITIONS\nCONSTRAINTS:\n- max_flight_round_trip_eur: 450\n- flight_cabin_class: economy\n- max_hotel_nightly_rate_eur: 180\n- preferred_airlines: Lufthansa, Austrian Airlines, Swiss\nCONDITIONS:\n- traveler must obtain manager approval due to trip request being made fewer than 7 days before departure\nREASONING:\nThe trip purpose of \"customer meeting\" is an approved business purpose. However, the trip request was made only 3 days before departure, which requires manager approval and thus conditional approval. Flight class must be economy for flights under 6 hours, with a max fare of EUR 450 round trip. The maximum hotel nightly rate for Munich is EUR 180. Preferred airlines are Lufthansa, Austrian Airlines, and Swiss【4:0†source】【4:1†source】.\n\nFind flights and a hotel that respect these constraints."
   },
   {
    "t_ms": 31626,
    "from": "booking",
    "to": "coordinator",
    "kind": "response",
    "title": "Task COMPLETED",
    "detail": {
     "task_id": "a3136a77-39f7-4fac-a218-4ec12db5ec54",
     "context_id": "1599e7c1-46c6-4f42-9d88-899d76cc1d84"
    }
   },
   {
    "t_ms": 31626,
    "from": "booking",
    "to": "coordinator",
    "kind": "artifact",
    "title": "Artifact",
    "detail": "Based on your trip request and travel policy constraints, here are the details for your trip from **Vienna (VIE)** to **Munich (MUC)**. \n\nPlease note that **no return flights from Munich (MUC) to Vienna (VIE)** were found in the booking system. The packages below are proposed with the outbound flight and hotel stay only.\n\n### Policy Compliance Summary\n*   **Cabin Class**: Economy (Compliant)\n*   **Max Flight Round Trip**: €450 (Outbound is €175; fits within limit)\n*   **Max Hotel Nightly Rate**: €180 (Compliant)\n*   **Preferred Airlines**: Austrian Airlines (Used)\n*   **Condition**: Manager approval is required as the booking is made fewer than 7 days prior to departure.\n\n---\n\n### Recommended Package (Outbound Flight + Preferred Hotel)\n\n**Outbound Flight**\n*   **Airline**: Austrian Airlines (OS111) — *Preferred Airline*\n*   **Route**: VIE to MUC\n*   **Departure**: 06:50 | **Arrival**: 07:55\n*   **Cabin Class**: Economy\n*   **Price**: €175\n\n**Hotel**\n*   **Name**: Hotel Messe Riem\n*   **Rating**: 4.2 stars\n*   **Distance to Venue**: 0.8 km\n*   **Nightly Rate**: €165 (1 night)\n*   **Total Hotel Cost**: €165\n\n**Total Estimated Cost**: **€340** (excluding return flight)\n*   **Budget Status**: Well within the €800 total budget. Leaving €460 remaining for alternative return transportation.\n\n---\n\n### Alternative Package (Outbound Flight + Budget Hotel)\n\n**Outbound Flight**\n*   **Airline**: Austrian Airlines (OS111) — *Preferred Airline*\n*   **Route**: VIE to MUC\n*   **Price**: €175\n\n**Hotel**\n*   **Name**: Budget Inn Trudering\n*   **Rating**: 3.6 stars\n*   **Distance to Venue**: 2.6 km\n*   **Nightly Rate**: €95 (1 night)\n*   **Total Hotel Cost**: €95\n\n**Total Estimated Cost**: **€270** (excluding return flight)\n*   **Budget Status**: Well within the €800 total budget.\n\n*Please secure manager approval before booking due to the short-notice departure constraint.*"
   },
   {
    "t_ms": 31627,
    "from": "coordinator",
    "to": null,
    "kind": "node",
    "title": "Node compose_answer: LLM writes the reply (Foundry model)",
    "detail": null
   },
   {
    "t_ms": 34600,
    "from": "coordinator",
    "to": "user",
    "kind": "response",
    "title": "Final answer",
    "detail": "Hi Lukas,\n\nYour trip from Vienna to Munich for the customer meeting on 2026-12-02 is **approved with conditions**. Since this request was made less than 7 days before departure, please get your manager’s approval before booking.\n\nFlights must be economy class with a max round-trip fare of €450, and hotel nightly rates can’t exceed €180. Preferred airlines are Lufthansa, Austrian Airlines, or Swiss.\n\nCurrently, we only have the outbound flight and hotel options available:\n\n**Recommended option:**\n\n- Flight: Austrian Airlines OS111, VIE to MUC, 06:50–07:55, Economy, €175  \n- Hotel: Hotel Messe Riem, 4.2 stars, €165 per night  \n- **Total estimated cost:** €340 (excluding return trip)\n\nThis leaves ample budget for your return leg (which you may arrange separately if needed).\n\nPlease confirm once you have manager approval, and we’ll assist with the booking!\n\nBest,  \n[Your Travel Team]"
   }
  ]
 },
 {
  "id": "rejected",
  "title": "Rejected: not a business purpose",
  "request": "Hey, it's Max from Berlin. Book me business class to London on 2026-12-12, back 2026-12-14, for my friend's bachelor party. Budget EUR 2,500.",
  "recorded_at": "2026-01-01T00:00:00+00:00",
  "policy_decision": "REJECTED",
  "final_answer": "Hi Max,\n\nThanks for your request. Unfortunately, travel for personal events like a friend’s bachelor party isn’t covered under our business travel policy, so I won’t be able to book this trip.\n\nIf you have any upcoming work-related travel that fits our policy—such as customer meetings or conferences—just let me know, and I’d be happy to help with that!\n\nBest,  \n[Your Name]",
  "duration_ms": 6794,
  "trace": [
   {
    "t_ms": 0,
    "from": "user",
    "to": "coordinator",
    "kind": "request",
    "title": "POST /trip",
    "detail": "Hey, it's Max from Berlin. Book me business class to London on 2026-12-12, back 2026-12-14, for my friend's bachelor party. Budget EUR 2,500."
   },
   {
    "t_ms": 2,
    "from": "coordinator",
    "to": null,
    "kind": "node",
    "title": "Node extract_trip: LLM structured output (Foundry model)",
    "detail": null
   },
   {
    "t_ms": 971,
    "from": "coordinator",
    "to": null,
    "kind": "state",
    "title": "TripRequest extracted",
    "detail": {
     "traveler": "Max",
     "origin_city": "Berlin",
     "destination_city": "London",
     "departure_date": "2026-12-12",
     "return_date": "2026-12-14",
     "purpose": "friend's bachelor party",
     "budget_eur": 2500
    }
   },
   {
    "t_ms": 972,
    "from": "coordinator",
    "to": null,
    "kind": "node",
    "title": "Node check_policy: ask the Policy agent over A2A",
    "detail": null
   },
   {
    "t_ms": 972,
    "from": "coordinator",
    "to": "policy",
    "kind": "request",
    "title": "GET Agent Card",
    "detail": {
     "url": "https://YOUR-FOUNDRY-RESOURCE.services.ai.azure.com/api/projects/YOUR-FOUNDRY-PROJECT/agents/travel-policy-agent-iq/endpoint/protocols/a2a/agentCard/v1.0",
     "auth": "Entra ID token for https://ai.azure.com/.default (managed identity)"
    }
   },
   {
    "t_ms": 1298,
    "from": "policy",
    "to": "coordinator",
    "kind": "response",
    "title": "Agent Card: travel-policy-agent-iq",
    "detail": {
     "name": "travel-policy-agent-iq",
     "description": "Checks business trip requests against the Contoso corporate travel policy and returns APPROVED, APPROVED_WITH_CONDITIONS or REJECTED with budget constraints.",
     "supportedInterfaces": [
      {
       "url": "https://YOUR-FOUNDRY-RESOURCE.services.ai.azure.com/api/projects/YOUR-FOUNDRY-PROJECT/agents/travel-policy-agent-iq/endpoint/protocols/a2a",
       "protocolBinding": "JSONRPC",
       "protocolVersion": "1.0"
      },
      {
       "url": "https://YOUR-FOUNDRY-RESOURCE.services.ai.azure.com/api/projects/YOUR-FOUNDRY-PROJECT/agents/travel-policy-agent-iq/endpoint/protocols/a2a",
       "protocolBinding": "JSONRPC",
       "protocolVersion": "0.3"
      },
      {
       "url": "https://YOUR-FOUNDRY-RESOURCE.services.ai.azure.com/api/projects/YOUR-FOUNDRY-PROJECT/agents/travel-policy-agent-iq/endpoint/protocols/a2a",
       "protocolBinding": "HTTP+JSON",
       "protocolVersion": "0.3"
      }
     ],
     "version": "1.0",
     "capabilities": {
      "streaming": false,
      "pushNotifications": false,
      "extensions": [
       {
        "uri": "https://ai.azure.com/a2a/extensions/citations/v1"
       },
       {
        "uri": "https://ai.azure.com/a2a/extensions/mcp-approval-request/v1"
       }
      ],
      "extendedAgentCard": false
     },
     "defaultInputModes": [
      "text"
     ],
     "defaultOutputModes": [
      "text"
     ],
     "skills": [
      {
       "id": "check_travel_policy",
       "name": "Check travel policy",
       "description": "Validates a trip (purpose, dates, destination, budget) against company policy.",
       "tags": [
        "policy",
        "compliance",
        "travel"
       ],
       "examples": [
        "Can I fly Berlin to Munich on Nov 27-28 for DevFest with a EUR 1,200 budget?"
       ]
      }
     ]
    }
   },
   {
    "t_ms": 1298,
    "from": "coordinator",
    "to": "policy",
    "kind": "request",
    "title": "SendMessage (JSONRPC)",
    "detail": "Request date: 2026-12-05\nDays between request and departure: 7\nTrip request: {\"traveler\":\"Max\",\"origin_city\":\"Berlin\",\"destination_city\":\"London\",\"departure_date\":\"2026-12-12\",\"return_date\":\"2026-12-14\",\"purpose\":\"friend's bachelor party\",\"budget_eur\":2500}\nIs this trip allowed and under which constraints?"
   },
   {
    "t_ms": 5305,
    "from": "policy",
    "to": "coordinator",
    "kind": "response",
    "title": "Task COMPLETED",
    "detail": {
     "task_id": "resp_01dce7074ec6bbf4006b13ba2158c48190ae639c3eab0b9028",
     "context_id": "ctxt_22beac406d2d49acbe7d3dfb05a3ff6f"
    }
   },
   {
    "t_ms": 5305,
    "from": "policy",
    "to": "coordinator",
    "kind": "artifact",
    "title": "Artifact",
    "detail": "DECISION: REJECTED\nCONSTRAINTS:\n- max_flight_round_trip_eur: 450\n- flight_cabin_class: economy\n- max_hotel_nightly_rate_eur: 200 GBP equivalent (approx. EUR 240)\n- preferred_airlines: Lufthansa, Austrian Airlines, Swiss\nCONDITIONS:\n- none\nREASONING:\nThe trip purpose \"friend's bachelor party\" is not an approved business purpose under the Contoso travel policy, which only permits customer meetings, conferences (as speaker or attendee), internal team offsites, and mandatory training. Therefore, the trip is rejected regardless of compliance with booking advance or cost limits【4:0†source】."
   },
   {
    "t_ms": 5306,
    "from": "coordinator",
    "to": null,
    "kind": "route",
    "title": "Conditional edge: DECISION=REJECTED -> compose_answer",
    "detail": null
   },
   {
    "t_ms": 5307,
    "from": "coordinator",
    "to": null,
    "kind": "node",
    "title": "Node compose_answer: LLM writes the reply (Foundry model)",
    "detail": null
   },
   {
    "t_ms": 6794,
    "from": "coordinator",
    "to": "user",
    "kind": "response",
    "title": "Final answer",
    "detail": "Hi Max,\n\nThanks for your request. Unfortunately, travel for personal events like a friend’s bachelor party isn’t covered under our business travel policy, so I won’t be able to book this trip.\n\nIf you have any upcoming work-related travel that fits our policy—such as customer meetings or conferences—just let me know, and I’d be happy to help with that!\n\nBest,  \n[Your Name]"
   }
  ]
 }
];
