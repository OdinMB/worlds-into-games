// Generated: what the server answers, held to the types the client keeps by hand (../api/types.ts).
// Never edit it: server/tests/test_api_samples.py says when it is behind and how to write it. Where
// a sample does not fit its type, the type is behind the server.

import type {
  ExchangeRequest,
  NewRunRequest,
  PastView,
  RestActionRequest,
  RunView,
  SetOutRequest,
  TellingEvent,
} from '../api/types'

/** The shapes `problemsOf` in ../api/client.ts reads. */
type Refusal = { problems: string[] } | { detail: string | Invalid[] }
type Invalid = { msg: string } & Record<string, unknown>

export const runs = [
  {
    "id": "00000000000000000000000000000000",
    "phase": "road",
    "position": 6,
    "road_length": 8,
    "rests": [
      {
        "index": 3,
        "name": "TO WRITE: place 1"
      },
      {
        "index": 6,
        "name": "TO WRITE: place 2"
      }
    ],
    "crew": [
      {
        "member": "member-1",
        "status": "wounded",
        "item": null,
        "wounds": [
          {
            "id": "wound-1",
            "name": "TO WRITE: wound 1, of the body",
            "cost": "TO WRITE: what a member with wound 1 cannot do, or does against their will"
          }
        ],
        "scars": [],
        "lost_at": null
      },
      {
        "member": "member-2",
        "status": "wounded",
        "item": null,
        "wounds": [
          {
            "id": "wound-1",
            "name": "TO WRITE: wound 1, of the body",
            "cost": "TO WRITE: what a member with wound 1 cannot do, or does against their will"
          }
        ],
        "scars": [
          {
            "id": "wound-2-scar",
            "name": "TO WRITE: the scar of wound 2",
            "gift": "TO WRITE: what they can do since then",
            "cost": "TO WRITE: what they can no longer do, or always do"
          }
        ],
        "lost_at": null
      },
      {
        "member": "member-3",
        "status": "wounded",
        "item": "item-3",
        "wounds": [
          {
            "id": "wound-1",
            "name": "TO WRITE: wound 1, of the body",
            "cost": "TO WRITE: what a member with wound 1 cannot do, or does against their will"
          }
        ],
        "scars": [],
        "lost_at": null
      },
      {
        "member": "member-4",
        "status": "wounded",
        "item": "item-4",
        "wounds": [
          {
            "id": "wound-1",
            "name": "TO WRITE: wound 1, of the body",
            "cost": "TO WRITE: what a member with wound 1 cannot do, or does against their will"
          }
        ],
        "scars": [],
        "lost_at": null
      },
      {
        "member": "member-5",
        "status": "wounded",
        "item": "item-5",
        "wounds": [
          {
            "id": "wound-1",
            "name": "TO WRITE: wound 1, of the body",
            "cost": "TO WRITE: what a member with wound 1 cannot do, or does against their will"
          }
        ],
        "scars": [],
        "lost_at": null
      }
    ],
    "spares": [
      "item-6",
      "item-6",
      "item-2"
    ],
    "rites": [
      "rite-1",
      "rite-3",
      "rite-2"
    ],
    "customs": [
      "custom-1",
      "custom-3"
    ],
    "next": {
      "index": 6,
      "challenge": {
        "id": "encounter-6",
        "name": "TO WRITE: encounter 6",
        "kind": "situation",
        "picture": "challenge.encounter-6.main",
        "opening": "TO WRITE: what the crew come upon, in two to four sentences. Something is wrong or in the way",
        "signs": [
          "TO WRITE: something odd that can be seen",
          "TO WRITE: something odd that can be heard, smelled or found"
        ],
        "stakes": "TO WRITE: what there is to win here and what there is to lose, in one sentence",
        "wait_passage": "TO WRITE: the crew stand before it, in two or three sentences, before anything happens"
      },
      "conditions": [
        {
          "id": "late-hour",
          "name": "TO WRITE: an hour",
          "description": "TO WRITE: what this hour is like, and what is asleep or awake"
        }
      ],
      "rumours": [],
      "face_up": [
        {
          "slot": "asks",
          "label": "What it asks",
          "facts": "TO WRITE: what it wants, first variant"
        }
      ],
      "face_down": [
        {
          "slot": "forbids",
          "label": "What it forbids"
        },
        {
          "slot": "third",
          "label": "TO WRITE: a third thing"
        }
      ],
      "clues": []
    },
    "rest": {
      "place": "place-2",
      "name": "TO WRITE: place 2",
      "picture": "place.place-2",
      "description": "TO WRITE: what the crew see and hear as they reach place 2, and who lives there",
      "actions": [
        {
          "id": "place-2-trade",
          "name": "TO WRITE: a trade",
          "description": "TO WRITE: who takes an item here, and what they give for it (item 4)",
          "cost": 1,
          "taken": false,
          "effect": {
            "kind": "trade",
            "gains": [
              "item-4"
            ]
          }
        },
        {
          "id": "place-2-learn",
          "name": "TO WRITE: something to learn",
          "description": "TO WRITE: who teaches the crew here, and what they want for it (rite 3, vow 1 or vow 2)",
          "cost": 1,
          "taken": false,
          "effect": {
            "kind": "learn",
            "teaches": [
              "rite-3",
              "custom-1",
              "custom-2"
            ]
          }
        },
        {
          "id": "place-2-recon",
          "name": "TO WRITE: a look ahead",
          "description": "TO WRITE: how the crew find out one thing about each of the next two encounters, at a price",
          "cost": 1,
          "taken": true,
          "effect": {
            "kind": "recon",
            "reveals": "part",
            "ahead": 2
          }
        },
        {
          "id": "place-2-tend",
          "name": "TO WRITE: a night of rest",
          "description": "TO WRITE: how everyone's wounds are tended here, until they are scars",
          "cost": 1,
          "taken": false,
          "effect": {
            "kind": "tend",
            "scope": "all"
          }
        }
      ],
      "actions_left": 2,
      "closed": false
    },
    "ahead": [
      {
        "index": 7,
        "challenge": "encounter-7",
        "name": "TO WRITE: encounter 7",
        "picture": "challenge.encounter-7.main",
        "face_up": [
          {
            "slot": "forbids",
            "label": "What it forbids",
            "facts": "TO WRITE: what nobody may do, third variant"
          }
        ],
        "clues": []
      }
    ],
    "history": [
      {
        "index": 0,
        "challenge": "encounter-4",
        "name": "TO WRITE: encounter 4",
        "picture": "challenge.encounter-4.main",
        "gained": [],
        "lost": [
          "TO WRITE: the price of leaving what it asks undone, in one sentence, with wound 1"
        ],
        "spent": [],
        "stayed_behind": [],
        "rest": null
      },
      {
        "index": 1,
        "challenge": "encounter-5",
        "name": "TO WRITE: encounter 5",
        "picture": "challenge.encounter-5.main",
        "gained": [
          "TO WRITE: the good end, in one sentence, with item 6 as its reward"
        ],
        "lost": [],
        "spent": [],
        "stayed_behind": [],
        "rest": null
      },
      {
        "index": 2,
        "challenge": "encounter-1",
        "name": "TO WRITE: encounter 1",
        "picture": "challenge.encounter-1.main",
        "gained": [],
        "lost": [
          "TO WRITE: the price of leaving what it asks undone, in one sentence, with wound 1"
        ],
        "spent": [],
        "stayed_behind": [],
        "rest": null
      },
      {
        "index": 3,
        "challenge": "encounter-8",
        "name": "TO WRITE: encounter 8",
        "picture": "challenge.encounter-8.main",
        "gained": [],
        "lost": [
          "TO WRITE: the price of leaving what it asks undone, in one sentence, with wound 1"
        ],
        "spent": [],
        "stayed_behind": [],
        "rest": {
          "place": "place-1",
          "name": "TO WRITE: place 1",
          "taken": [
            {
              "kind": "trade",
              "action": "place-1-trade",
              "name": "TO WRITE: a trade",
              "paid": "item-6",
              "gained": [
                "item-2",
                "item-6"
              ]
            },
            {
              "kind": "learn",
              "action": "place-1-learn",
              "name": "TO WRITE: something to learn",
              "paid": "item-1",
              "learned": "rite-2"
            },
            {
              "kind": "recon",
              "action": "place-1-recon",
              "name": "TO WRITE: someone to ask",
              "paid": null,
              "face_up": [],
              "clues": [
                {
                  "index": 3,
                  "name": "TO WRITE: encounter 8",
                  "wording": "TO WRITE: a hint at the third variant of the third thing"
                }
              ]
            }
          ]
        }
      },
      {
        "index": 4,
        "challenge": "encounter-2",
        "name": "TO WRITE: encounter 2",
        "picture": "challenge.encounter-2.main",
        "gained": [],
        "lost": [
          "TO WRITE: the price of leaving what it asks undone, in one sentence, with wound 1"
        ],
        "spent": [],
        "stayed_behind": [],
        "rest": null
      },
      {
        "index": 5,
        "challenge": "encounter-3",
        "name": "TO WRITE: encounter 3",
        "picture": "challenge.encounter-3.main",
        "gained": [
          "TO WRITE: the good end, in one sentence, with item 6 as its reward"
        ],
        "lost": [],
        "spent": [],
        "stayed_behind": [],
        "rest": null
      }
    ],
    "end": null
  },
  {
    "id": "00000000000000000000000000000000",
    "phase": "road",
    "position": 1,
    "road_length": 8,
    "rests": [
      {
        "index": 3,
        "name": null
      },
      {
        "index": 6,
        "name": null
      }
    ],
    "crew": [
      {
        "member": "member-1",
        "status": "wounded",
        "item": "item-1",
        "wounds": [
          {
            "id": "wound-1",
            "name": "TO WRITE: wound 1, of the body",
            "cost": "TO WRITE: what a member with wound 1 cannot do, or does against their will"
          }
        ],
        "scars": [],
        "lost_at": null
      },
      {
        "member": "member-2",
        "status": "fresh",
        "item": "item-2",
        "wounds": [],
        "scars": [],
        "lost_at": null
      },
      {
        "member": "member-3",
        "status": "fresh",
        "item": "item-3",
        "wounds": [],
        "scars": [],
        "lost_at": null
      },
      {
        "member": "member-4",
        "status": "fresh",
        "item": "item-4",
        "wounds": [],
        "scars": [],
        "lost_at": null
      },
      {
        "member": "member-5",
        "status": "lost",
        "item": "item-5",
        "wounds": [],
        "scars": [],
        "lost_at": 0
      }
    ],
    "spares": [],
    "rites": [
      "rite-1",
      "rite-3"
    ],
    "customs": [
      "custom-1",
      "custom-3"
    ],
    "next": {
      "index": 1,
      "challenge": {
        "id": "encounter-5",
        "name": "TO WRITE: encounter 5",
        "kind": "situation",
        "picture": "challenge.encounter-5.main",
        "opening": "TO WRITE: what the crew come upon, in two to four sentences. Something is wrong or in the way",
        "signs": [
          "TO WRITE: something odd that can be seen",
          "TO WRITE: something odd that can be heard, smelled or found"
        ],
        "stakes": "TO WRITE: what there is to win here and what there is to lose, in one sentence",
        "wait_passage": "TO WRITE: the crew stand before it, in two or three sentences, before anything happens"
      },
      "conditions": [
        {
          "id": "late-hour",
          "name": "TO WRITE: an hour",
          "description": "TO WRITE: what this hour is like, and what is asleep or awake"
        },
        {
          "id": "rough-weather",
          "name": "TO WRITE: a weather",
          "description": "TO WRITE: what this weather does to sight, sound and footing"
        }
      ],
      "rumours": [
        "TO WRITE: what people say about encounter 5, true only for the first thing it may want"
      ],
      "face_up": [
        {
          "slot": "asks",
          "label": "What it asks",
          "facts": "TO WRITE: what it wants, second variant"
        },
        {
          "slot": "forbids",
          "label": "What it forbids",
          "facts": "TO WRITE: what nobody may do, second variant"
        },
        {
          "slot": "third",
          "label": "TO WRITE: a third thing",
          "facts": "TO WRITE: the third thing, first variant"
        }
      ],
      "face_down": [],
      "clues": []
    },
    "rest": null,
    "ahead": [
      {
        "index": 2,
        "challenge": "encounter-1",
        "name": "TO WRITE: encounter 1",
        "picture": "challenge.encounter-1.main",
        "face_up": [],
        "clues": [
          {
            "wording": "TO WRITE: a hint at the first thing it may want",
            "place": "TO WRITE: place 2"
          }
        ]
      }
    ],
    "history": [
      {
        "index": 0,
        "challenge": "an-older-one",
        "name": "an-older-one",
        "picture": null,
        "gained": [],
        "lost": [
          "TO WRITE: the price of leaving what it asks undone, in one sentence, with wound 1"
        ],
        "spent": [
          "TO WRITE: item 1"
        ],
        "stayed_behind": [
          "member-5"
        ],
        "rest": {
          "place": "place-1",
          "name": "TO WRITE: place 1",
          "taken": [
            {
              "kind": "trade",
              "action": "place-2-trade",
              "name": "TO WRITE: a trade",
              "paid": null,
              "gained": [
                "item-4"
              ]
            },
            {
              "kind": "tend",
              "action": "place-2-tend",
              "name": "TO WRITE: a night of rest",
              "paid": null,
              "tended": [
                {
                  "member": "member-2",
                  "wound": "TO WRITE: wound 1, of the body"
                }
              ]
            },
            {
              "kind": "learn",
              "action": "place-2-learn",
              "name": "TO WRITE: something to learn",
              "paid": null,
              "learned": "rite-1"
            },
            {
              "kind": "recon",
              "action": "place-2-recon",
              "name": "TO WRITE: a look ahead",
              "paid": null,
              "face_up": [
                {
                  "index": 1,
                  "name": "TO WRITE: encounter 5",
                  "slot": "asks",
                  "label": "What it asks",
                  "facts": "TO WRITE: what it wants, second variant"
                },
                {
                  "index": 1,
                  "name": "TO WRITE: encounter 5",
                  "slot": "forbids",
                  "label": "What it forbids",
                  "facts": "TO WRITE: what nobody may do, second variant"
                },
                {
                  "index": 1,
                  "name": "TO WRITE: encounter 5",
                  "slot": "third",
                  "label": "TO WRITE: a third thing",
                  "facts": "TO WRITE: the third thing, first variant"
                }
              ],
              "clues": [
                {
                  "index": 2,
                  "name": "TO WRITE: encounter 1",
                  "wording": "TO WRITE: a hint at the first thing it may want"
                }
              ]
            }
          ]
        }
      }
    ],
    "end": null
  },
  {
    "id": "00000000000000000000000000000000",
    "phase": "telling",
    "position": 3,
    "road_length": 8,
    "rests": [
      {
        "index": 3,
        "name": "TO WRITE: place 1"
      },
      {
        "index": 6,
        "name": null
      }
    ],
    "crew": [
      {
        "member": "member-1",
        "status": "wounded",
        "item": null,
        "wounds": [
          {
            "id": "wound-1",
            "name": "TO WRITE: wound 1, of the body",
            "cost": "TO WRITE: what a member with wound 1 cannot do, or does against their will"
          }
        ],
        "scars": [],
        "lost_at": null
      },
      {
        "member": "member-2",
        "status": "wounded",
        "item": "item-2",
        "wounds": [
          {
            "id": "wound-1",
            "name": "TO WRITE: wound 1, of the body",
            "cost": "TO WRITE: what a member with wound 1 cannot do, or does against their will"
          }
        ],
        "scars": [
          {
            "id": "wound-2-scar",
            "name": "TO WRITE: the scar of wound 2",
            "gift": "TO WRITE: what they can do since then",
            "cost": "TO WRITE: what they can no longer do, or always do"
          }
        ],
        "lost_at": null
      },
      {
        "member": "member-3",
        "status": "fresh",
        "item": "item-3",
        "wounds": [],
        "scars": [],
        "lost_at": null
      },
      {
        "member": "member-4",
        "status": "wounded",
        "item": "item-4",
        "wounds": [
          {
            "id": "wound-1",
            "name": "TO WRITE: wound 1, of the body",
            "cost": "TO WRITE: what a member with wound 1 cannot do, or does against their will"
          }
        ],
        "scars": [],
        "lost_at": null
      },
      {
        "member": "member-5",
        "status": "fresh",
        "item": "item-5",
        "wounds": [],
        "scars": [],
        "lost_at": null
      }
    ],
    "spares": [
      "item-2",
      "item-6"
    ],
    "rites": [
      "rite-1",
      "rite-3",
      "rite-2"
    ],
    "customs": [
      "custom-1",
      "custom-3"
    ],
    "next": {
      "index": 3,
      "challenge": {
        "id": "encounter-8",
        "name": "TO WRITE: encounter 8",
        "kind": "situation",
        "picture": "challenge.encounter-8.main",
        "opening": "TO WRITE: what the crew come upon, in two to four sentences. Something is wrong or in the way",
        "signs": [
          "TO WRITE: something odd that can be seen",
          "TO WRITE: something odd that can be heard, smelled or found"
        ],
        "stakes": "TO WRITE: what there is to win here and what there is to lose, in one sentence",
        "wait_passage": "TO WRITE: the crew stand before it, in two or three sentences, before anything happens"
      },
      "conditions": [
        {
          "id": "rough-weather",
          "name": "TO WRITE: a weather",
          "description": "TO WRITE: what this weather does to sight, sound and footing"
        },
        {
          "id": "someone-was-here",
          "name": "TO WRITE: a state of things",
          "description": "TO WRITE: what has happened here shortly before the crew arrive"
        }
      ],
      "rumours": [
        "TO WRITE: what people say about encounter 8, true only for the first thing it may want"
      ],
      "face_up": [],
      "face_down": [
        {
          "slot": "asks",
          "label": "What it asks"
        },
        {
          "slot": "forbids",
          "label": "What it forbids"
        },
        {
          "slot": "third",
          "label": "TO WRITE: a third thing"
        }
      ],
      "clues": [
        {
          "wording": "TO WRITE: a hint at the third variant of the third thing",
          "place": "TO WRITE: place 1"
        }
      ]
    },
    "rest": {
      "place": "place-1",
      "name": "TO WRITE: place 1",
      "picture": "place.place-1",
      "description": "TO WRITE: what the crew see and hear as they reach place 1, and who lives there",
      "actions": [
        {
          "id": "place-1-trade",
          "name": "TO WRITE: a trade",
          "description": "TO WRITE: who takes an item here, and what they give for it (item 2 and item 6)",
          "cost": 1,
          "taken": true,
          "effect": {
            "kind": "trade",
            "gains": [
              "item-2",
              "item-6"
            ]
          }
        },
        {
          "id": "place-1-learn",
          "name": "TO WRITE: something to learn",
          "description": "TO WRITE: who teaches the crew here, and what they want for it (rite 1, rite 2 or vow 3)",
          "cost": 1,
          "taken": true,
          "effect": {
            "kind": "learn",
            "teaches": [
              "rite-1",
              "rite-2",
              "custom-3"
            ]
          }
        },
        {
          "id": "place-1-recon",
          "name": "TO WRITE: someone to ask",
          "description": "TO WRITE: who talks here, so that the crew hear a hint about the next encounter",
          "cost": 0,
          "taken": true,
          "effect": {
            "kind": "recon",
            "reveals": "clue",
            "ahead": 1
          }
        },
        {
          "id": "place-1-tend",
          "name": "TO WRITE: a healer",
          "description": "TO WRITE: who tends a wound here, and how, until it is a scar",
          "cost": 1,
          "taken": false,
          "effect": {
            "kind": "tend",
            "scope": "one"
          }
        }
      ],
      "actions_left": 0,
      "closed": false
    },
    "ahead": [],
    "history": [
      {
        "index": 0,
        "challenge": "encounter-4",
        "name": "TO WRITE: encounter 4",
        "picture": "challenge.encounter-4.main",
        "gained": [],
        "lost": [
          "TO WRITE: the price of leaving what it asks undone, in one sentence, with wound 1"
        ],
        "spent": [],
        "stayed_behind": [],
        "rest": null
      },
      {
        "index": 1,
        "challenge": "encounter-5",
        "name": "TO WRITE: encounter 5",
        "picture": "challenge.encounter-5.main",
        "gained": [
          "TO WRITE: the good end, in one sentence, with item 6 as its reward"
        ],
        "lost": [],
        "spent": [],
        "stayed_behind": [],
        "rest": null
      },
      {
        "index": 2,
        "challenge": "encounter-1",
        "name": "TO WRITE: encounter 1",
        "picture": "challenge.encounter-1.main",
        "gained": [],
        "lost": [
          "TO WRITE: the price of leaving what it asks undone, in one sentence, with wound 1"
        ],
        "spent": [],
        "stayed_behind": [],
        "rest": null
      }
    ],
    "end": null
  },
  {
    "id": "00000000000000000000000000000000",
    "phase": "ended",
    "position": 0,
    "road_length": 8,
    "rests": [
      {
        "index": 3,
        "name": null
      },
      {
        "index": 6,
        "name": null
      }
    ],
    "crew": [
      {
        "member": "member-1",
        "status": "fresh",
        "item": "item-1",
        "wounds": [],
        "scars": [],
        "lost_at": null
      },
      {
        "member": "member-2",
        "status": "fresh",
        "item": "item-2",
        "wounds": [],
        "scars": [],
        "lost_at": null
      },
      {
        "member": "member-3",
        "status": "fresh",
        "item": "item-3",
        "wounds": [],
        "scars": [],
        "lost_at": null
      },
      {
        "member": "member-4",
        "status": "fresh",
        "item": "item-4",
        "wounds": [],
        "scars": [],
        "lost_at": null
      },
      {
        "member": "member-5",
        "status": "fresh",
        "item": "item-5",
        "wounds": [],
        "scars": [],
        "lost_at": null
      }
    ],
    "spares": [],
    "rites": [
      "rite-1",
      "rite-3"
    ],
    "customs": [
      "custom-1",
      "custom-3"
    ],
    "next": null,
    "rest": null,
    "ahead": [],
    "history": [],
    "end": {
      "reason": "left",
      "at": 0
    }
  },
  {
    "id": "00000000000000000000000000000000",
    "phase": "ended",
    "position": 0,
    "road_length": 8,
    "rests": [
      {
        "index": 3,
        "name": null
      },
      {
        "index": 6,
        "name": null
      }
    ],
    "crew": [
      {
        "member": "member-1",
        "status": "lost",
        "item": "item-1",
        "wounds": [],
        "scars": [],
        "lost_at": 0
      },
      {
        "member": "member-2",
        "status": "lost",
        "item": "item-2",
        "wounds": [],
        "scars": [],
        "lost_at": 0
      },
      {
        "member": "member-3",
        "status": "lost",
        "item": "item-3",
        "wounds": [],
        "scars": [],
        "lost_at": 0
      },
      {
        "member": "member-4",
        "status": "fresh",
        "item": "item-4",
        "wounds": [],
        "scars": [],
        "lost_at": null
      },
      {
        "member": "member-5",
        "status": "fresh",
        "item": "item-5",
        "wounds": [],
        "scars": [],
        "lost_at": null
      }
    ],
    "spares": [],
    "rites": [
      "rite-1",
      "rite-3"
    ],
    "customs": [
      "custom-1",
      "custom-3"
    ],
    "next": null,
    "rest": null,
    "ahead": [],
    "history": [],
    "end": {
      "reason": "too-few-walk",
      "at": 0
    }
  }
] satisfies RunView[]

export const tellingEvents = [
  {
    "name": "told",
    "data": {
      "epilogue": "There is more to come beyond the threshold.",
      "picture": "challenge.encounter-7.main",
      "debrief": [
        {
          "member": "member-1",
          "line": "TO WRITE: member 1 has a word to say."
        },
        {
          "member": "member-2",
          "line": "TO WRITE: member 2 has a word to say."
        }
      ],
      "run": {
        "id": "00000000000000000000000000000000",
        "phase": "ended",
        "position": 8,
        "road_length": 8,
        "rests": [
          {
            "index": 3,
            "name": "TO WRITE: place 1"
          },
          {
            "index": 6,
            "name": "TO WRITE: place 2"
          }
        ],
        "crew": [
          {
            "member": "member-1",
            "status": "fresh",
            "item": null,
            "wounds": [],
            "scars": [
              {
                "id": "wound-1-scar",
                "name": "TO WRITE: the scar of wound 1",
                "gift": "TO WRITE: what they can do since then",
                "cost": "TO WRITE: what they can no longer do, or always do"
              }
            ],
            "lost_at": null
          },
          {
            "member": "member-2",
            "status": "wounded",
            "item": null,
            "wounds": [
              {
                "id": "wound-1",
                "name": "TO WRITE: wound 1, of the body",
                "cost": "TO WRITE: what a member with wound 1 cannot do, or does against their will"
              }
            ],
            "scars": [
              {
                "id": "wound-2-scar",
                "name": "TO WRITE: the scar of wound 2",
                "gift": "TO WRITE: what they can do since then",
                "cost": "TO WRITE: what they can no longer do, or always do"
              },
              {
                "id": "wound-1-scar",
                "name": "TO WRITE: the scar of wound 1",
                "gift": "TO WRITE: what they can do since then",
                "cost": "TO WRITE: what they can no longer do, or always do"
              }
            ],
            "lost_at": null
          },
          {
            "member": "member-3",
            "status": "fresh",
            "item": "item-3",
            "wounds": [],
            "scars": [
              {
                "id": "wound-1-scar",
                "name": "TO WRITE: the scar of wound 1",
                "gift": "TO WRITE: what they can do since then",
                "cost": "TO WRITE: what they can no longer do, or always do"
              }
            ],
            "lost_at": null
          },
          {
            "member": "member-4",
            "status": "fresh",
            "item": "item-4",
            "wounds": [],
            "scars": [
              {
                "id": "wound-1-scar",
                "name": "TO WRITE: the scar of wound 1",
                "gift": "TO WRITE: what they can do since then",
                "cost": "TO WRITE: what they can no longer do, or always do"
              }
            ],
            "lost_at": null
          },
          {
            "member": "member-5",
            "status": "fresh",
            "item": "item-5",
            "wounds": [],
            "scars": [
              {
                "id": "wound-1-scar",
                "name": "TO WRITE: the scar of wound 1",
                "gift": "TO WRITE: what they can do since then",
                "cost": "TO WRITE: what they can no longer do, or always do"
              }
            ],
            "lost_at": null
          }
        ],
        "spares": [
          "item-2",
          "item-4",
          "item-6"
        ],
        "rites": [
          "rite-1",
          "rite-3",
          "rite-2"
        ],
        "customs": [
          "custom-1",
          "custom-3"
        ],
        "next": null,
        "rest": null,
        "ahead": [],
        "history": [
          {
            "index": 0,
            "challenge": "encounter-4",
            "name": "TO WRITE: encounter 4",
            "picture": "challenge.encounter-4.main",
            "gained": [],
            "lost": [
              "TO WRITE: the price of leaving what it asks undone, in one sentence, with wound 1"
            ],
            "spent": [],
            "stayed_behind": [],
            "rest": null
          },
          {
            "index": 1,
            "challenge": "encounter-5",
            "name": "TO WRITE: encounter 5",
            "picture": "challenge.encounter-5.main",
            "gained": [
              "TO WRITE: the good end, in one sentence, with item 6 as its reward"
            ],
            "lost": [],
            "spent": [],
            "stayed_behind": [],
            "rest": null
          },
          {
            "index": 2,
            "challenge": "encounter-1",
            "name": "TO WRITE: encounter 1",
            "picture": "challenge.encounter-1.main",
            "gained": [],
            "lost": [
              "TO WRITE: the price of leaving what it asks undone, in one sentence, with wound 1"
            ],
            "spent": [],
            "stayed_behind": [],
            "rest": null
          },
          {
            "index": 3,
            "challenge": "encounter-8",
            "name": "TO WRITE: encounter 8",
            "picture": "challenge.encounter-8.main",
            "gained": [],
            "lost": [
              "TO WRITE: the price of leaving what it asks undone, in one sentence, with wound 1"
            ],
            "spent": [],
            "stayed_behind": [],
            "rest": {
              "place": "place-1",
              "name": "TO WRITE: place 1",
              "taken": [
                {
                  "kind": "trade",
                  "action": "place-1-trade",
                  "name": "TO WRITE: a trade",
                  "paid": "item-6",
                  "gained": [
                    "item-2",
                    "item-6"
                  ]
                },
                {
                  "kind": "learn",
                  "action": "place-1-learn",
                  "name": "TO WRITE: something to learn",
                  "paid": "item-1",
                  "learned": "rite-2"
                },
                {
                  "kind": "recon",
                  "action": "place-1-recon",
                  "name": "TO WRITE: someone to ask",
                  "paid": null,
                  "face_up": [],
                  "clues": [
                    {
                      "index": 3,
                      "name": "TO WRITE: encounter 8",
                      "wording": "TO WRITE: a hint at the third variant of the third thing"
                    }
                  ]
                }
              ]
            }
          },
          {
            "index": 4,
            "challenge": "encounter-2",
            "name": "TO WRITE: encounter 2",
            "picture": "challenge.encounter-2.main",
            "gained": [],
            "lost": [
              "TO WRITE: the price of leaving what it asks undone, in one sentence, with wound 1"
            ],
            "spent": [],
            "stayed_behind": [],
            "rest": null
          },
          {
            "index": 5,
            "challenge": "encounter-3",
            "name": "TO WRITE: encounter 3",
            "picture": "challenge.encounter-3.main",
            "gained": [
              "TO WRITE: the good end, in one sentence, with item 6 as its reward"
            ],
            "lost": [],
            "spent": [],
            "stayed_behind": [],
            "rest": null
          },
          {
            "index": 6,
            "challenge": "encounter-6",
            "name": "TO WRITE: encounter 6",
            "picture": "challenge.encounter-6.main",
            "gained": [
              "TO WRITE: the good end, in one sentence, with item 6 as its reward"
            ],
            "lost": [],
            "spent": [],
            "stayed_behind": [],
            "rest": {
              "place": "place-2",
              "name": "TO WRITE: place 2",
              "taken": [
                {
                  "kind": "recon",
                  "action": "place-2-recon",
                  "name": "TO WRITE: a look ahead",
                  "paid": "item-2",
                  "face_up": [
                    {
                      "index": 6,
                      "name": "TO WRITE: encounter 6",
                      "slot": "asks",
                      "label": "What it asks",
                      "facts": "TO WRITE: what it wants, first variant"
                    },
                    {
                      "index": 7,
                      "name": "TO WRITE: encounter 7",
                      "slot": "forbids",
                      "label": "What it forbids",
                      "facts": "TO WRITE: what nobody may do, third variant"
                    }
                  ],
                  "clues": []
                },
                {
                  "kind": "tend",
                  "action": "place-2-tend",
                  "name": "TO WRITE: a night of rest",
                  "paid": "item-6",
                  "tended": [
                    {
                      "member": "member-1",
                      "wound": "TO WRITE: wound 1, of the body"
                    },
                    {
                      "member": "member-2",
                      "wound": "TO WRITE: wound 1, of the body"
                    },
                    {
                      "member": "member-3",
                      "wound": "TO WRITE: wound 1, of the body"
                    },
                    {
                      "member": "member-4",
                      "wound": "TO WRITE: wound 1, of the body"
                    },
                    {
                      "member": "member-5",
                      "wound": "TO WRITE: wound 1, of the body"
                    }
                  ]
                },
                {
                  "kind": "trade",
                  "action": "place-2-trade",
                  "name": "TO WRITE: a trade",
                  "paid": "item-6",
                  "gained": [
                    "item-4"
                  ]
                }
              ]
            }
          },
          {
            "index": 7,
            "challenge": "encounter-7",
            "name": "TO WRITE: encounter 7",
            "picture": "challenge.encounter-7.main",
            "gained": [],
            "lost": [
              "TO WRITE: the price of leaving what it asks undone, in one sentence, with wound 1"
            ],
            "spent": [],
            "stayed_behind": [],
            "rest": null
          }
        ],
        "end": {
          "reason": "arrived",
          "at": 7
        }
      }
    }
  },
  {
    "name": "beat",
    "data": {
      "turn": 1,
      "actor": "member-2",
      "action": "steps up",
      "target": null,
      "item": null,
      "lights": [
        "member-2"
      ],
      "line": "TO WRITE: member 2 steps up.",
      "pictures": [
        "crew.member-2"
      ],
      "close_up": null
    }
  },
  {
    "name": "step-end",
    "data": {
      "turn": 3,
      "consequence": {
        "name": "TO WRITE: the price of leaving what it asks undone, in one sentence, with wound 1",
        "kind": "lost",
        "grave": false,
        "target": "member-2"
      }
    }
  },
  {
    "name": "beat",
    "data": {
      "turn": 3,
      "actor": "member-3",
      "action": "steps up",
      "target": "encounter-5",
      "item": "item-3",
      "lights": [
        "member-3",
        "item-3"
      ],
      "line": "TO WRITE: member 3 steps up.",
      "pictures": [
        "crew.member-3",
        "item.item-3"
      ],
      "close_up": "item-3"
    }
  },
  {
    "name": "step-end",
    "data": {
      "turn": 2,
      "consequence": {
        "name": "TO WRITE: the good end, in one sentence, with item 6 as its reward",
        "kind": "gained",
        "grave": false,
        "target": null
      }
    }
  },
  {
    "name": "untold",
    "data": {
      "failure": "rejected",
      "run": {
        "id": "00000000000000000000000000000000",
        "phase": "road",
        "position": 0,
        "road_length": 8,
        "rests": [
          {
            "index": 3,
            "name": null
          },
          {
            "index": 6,
            "name": null
          }
        ],
        "crew": [
          {
            "member": "member-1",
            "status": "fresh",
            "item": "item-1",
            "wounds": [],
            "scars": [],
            "lost_at": null
          },
          {
            "member": "member-2",
            "status": "fresh",
            "item": "item-2",
            "wounds": [],
            "scars": [],
            "lost_at": null
          },
          {
            "member": "member-3",
            "status": "fresh",
            "item": "item-3",
            "wounds": [],
            "scars": [],
            "lost_at": null
          },
          {
            "member": "member-4",
            "status": "fresh",
            "item": "item-4",
            "wounds": [],
            "scars": [],
            "lost_at": null
          },
          {
            "member": "member-5",
            "status": "fresh",
            "item": "item-5",
            "wounds": [],
            "scars": [],
            "lost_at": null
          }
        ],
        "spares": [],
        "rites": [
          "rite-1",
          "rite-3"
        ],
        "customs": [
          "custom-1",
          "custom-3"
        ],
        "next": {
          "index": 0,
          "challenge": {
            "id": "encounter-4",
            "name": "TO WRITE: encounter 4",
            "kind": "situation",
            "picture": "challenge.encounter-4.main",
            "opening": "TO WRITE: what the crew come upon, in two to four sentences. Something is wrong or in the way",
            "signs": [
              "TO WRITE: something odd that can be seen",
              "TO WRITE: something odd that can be heard, smelled or found"
            ],
            "stakes": "TO WRITE: what there is to win here and what there is to lose, in one sentence",
            "wait_passage": "TO WRITE: the crew stand before it, in two or three sentences, before anything happens"
          },
          "conditions": [
            {
              "id": "late-hour",
              "name": "TO WRITE: an hour",
              "description": "TO WRITE: what this hour is like, and what is asleep or awake"
            }
          ],
          "rumours": [
            "TO WRITE: what people say about encounter 4, true only for the first thing it may want"
          ],
          "face_up": [],
          "face_down": [
            {
              "slot": "asks",
              "label": "What it asks"
            },
            {
              "slot": "forbids",
              "label": "What it forbids"
            },
            {
              "slot": "third",
              "label": "TO WRITE: a third thing"
            }
          ],
          "clues": []
        },
        "rest": null,
        "ahead": [],
        "history": [],
        "end": null
      }
    }
  },
  {
    "name": "step",
    "data": {
      "turn": 1,
      "title": "The first turn"
    }
  },
  {
    "name": "step-end",
    "data": {
      "turn": 1,
      "consequence": null
    }
  },
  {
    "name": "retold",
    "data": {}
  }
] satisfies TellingEvent[]

export const pasts = [
  {
    "challenge": {
      "id": "encounter-4",
      "name": "TO WRITE: encounter 4",
      "kind": "situation",
      "picture": "challenge.encounter-4.main",
      "opening": "TO WRITE: what the crew come upon, in two to four sentences. Something is wrong or in the way",
      "signs": [
        "TO WRITE: something odd that can be seen",
        "TO WRITE: something odd that can be heard, smelled or found"
      ],
      "stakes": "TO WRITE: what there is to win here and what there is to lose, in one sentence",
      "wait_passage": "TO WRITE: the crew stand before it, in two or three sentences, before anything happens"
    },
    "parts": [
      {
        "name": "step",
        "data": {
          "turn": 1,
          "title": "The first turn"
        }
      },
      {
        "name": "beat",
        "data": {
          "turn": 1,
          "actor": "encounter-4",
          "action": "moves",
          "target": null,
          "item": null,
          "lights": [],
          "line": "TO WRITE: encounter 4 makes its move.",
          "pictures": [
            "challenge.encounter-4.main",
            "rite.rite-1"
          ],
          "close_up": null
        }
      },
      {
        "name": "beat",
        "data": {
          "turn": 1,
          "actor": "member-2",
          "action": "steps up",
          "target": null,
          "item": null,
          "lights": [
            "member-2"
          ],
          "line": "TO WRITE: member 2 steps up.",
          "pictures": [
            "crew.member-2"
          ],
          "close_up": null
        }
      },
      {
        "name": "beat",
        "data": {
          "turn": 1,
          "actor": "member-2",
          "action": "steps up",
          "target": "encounter-4",
          "item": null,
          "lights": [
            "member-2"
          ],
          "line": "TO WRITE: member 2 steps up.",
          "pictures": [
            "crew.member-2"
          ],
          "close_up": null
        }
      },
      {
        "name": "beat",
        "data": {
          "turn": 1,
          "actor": "member-2",
          "action": "steps up",
          "target": "encounter-4",
          "item": null,
          "lights": [
            "member-2"
          ],
          "line": "TO WRITE: member 2 steps up.",
          "pictures": [
            "crew.member-2"
          ],
          "close_up": null
        }
      },
      {
        "name": "step-end",
        "data": {
          "turn": 1,
          "consequence": null
        }
      },
      {
        "name": "step",
        "data": {
          "turn": 2,
          "title": "The second turn"
        }
      },
      {
        "name": "beat",
        "data": {
          "turn": 2,
          "actor": "member-2",
          "action": "steps up",
          "target": "encounter-4",
          "item": null,
          "lights": [
            "member-2"
          ],
          "line": "TO WRITE: member 2 steps up.",
          "pictures": [
            "crew.member-2"
          ],
          "close_up": null
        }
      },
      {
        "name": "beat",
        "data": {
          "turn": 2,
          "actor": "member-2",
          "action": "steps up",
          "target": null,
          "item": null,
          "lights": [
            "member-2"
          ],
          "line": "TO WRITE: member 2 steps up.",
          "pictures": [
            "crew.member-2"
          ],
          "close_up": null
        }
      },
      {
        "name": "step-end",
        "data": {
          "turn": 2,
          "consequence": null
        }
      },
      {
        "name": "step",
        "data": {
          "turn": 3,
          "title": "The third turn"
        }
      },
      {
        "name": "beat",
        "data": {
          "turn": 3,
          "actor": "crew",
          "action": "holds together",
          "target": null,
          "item": null,
          "lights": [],
          "line": "The crew keep to their ways.",
          "pictures": [
            "challenge.encounter-4.main"
          ],
          "close_up": null
        }
      },
      {
        "name": "beat",
        "data": {
          "turn": 3,
          "actor": "member-2",
          "action": "steps up",
          "target": null,
          "item": null,
          "lights": [
            "member-2"
          ],
          "line": "TO WRITE: member 2 steps up.",
          "pictures": [
            "crew.member-2"
          ],
          "close_up": null
        }
      },
      {
        "name": "beat",
        "data": {
          "turn": 3,
          "actor": "member-2",
          "action": "steps up",
          "target": null,
          "item": "item-2",
          "lights": [
            "member-2",
            "item-2"
          ],
          "line": "TO WRITE: member 2 steps up.",
          "pictures": [
            "crew.member-2"
          ],
          "close_up": "item-2"
        }
      },
      {
        "name": "step-end",
        "data": {
          "turn": 3,
          "consequence": {
            "name": "TO WRITE: the price of leaving what it asks undone, in one sentence, with wound 1",
            "kind": "lost",
            "grave": false,
            "target": "member-2"
          }
        }
      }
    ],
    "told": {
      "epilogue": "There is more to come beyond the threshold.",
      "picture": "challenge.encounter-4.main",
      "debrief": [
        {
          "member": "member-2",
          "line": "TO WRITE: member 2 has a word to say."
        },
        {
          "member": "member-3",
          "line": "TO WRITE: member 3 has a word to say."
        }
      ]
    }
  }
] satisfies PastView[]

export const refusals = [
  {
    "problems": [
      "pick five crew members, or ask for them to be drawn; one of the two"
    ]
  },
  {
    "detail": "no such run"
  },
  {
    "detail": [
      {
        "type": "tuple_type",
        "loc": [
          "body",
          "crew"
        ],
        "msg": "Input should be a valid tuple",
        "input": 5
      }
    ]
  }
] satisfies Refusal[]

export const newRuns = [
  {
    "crew": [
      "member-1",
      "member-2",
      "member-3",
      "member-4",
      "member-5"
    ]
  },
  {
    "randomize": true
  }
] satisfies NewRunRequest[]

export const setOuts = [
  {
    "forward": [
      {
        "member": "member-2",
        "stance": "lead",
        "carries_item": true
      },
      {
        "member": "member-3",
        "stance": "lead",
        "carries_item": true
      }
    ],
    "rite": "rite-1",
    "customs": [
      "custom-1"
    ]
  }
] satisfies SetOutRequest[]

export const restActions = [
  {
    "action": "place-1-trade",
    "paid": "item-6",
    "payer": null,
    "patient": null,
    "wound": null,
    "learned": null
  },
  {
    "action": "place-1-learn",
    "paid": "item-1",
    "payer": null,
    "patient": null,
    "wound": null,
    "learned": "rite-2"
  },
  {
    "action": "place-1-recon",
    "paid": null,
    "payer": null,
    "patient": null,
    "wound": null,
    "learned": null
  }
] satisfies RestActionRequest[]

export const exchanges = [
  {
    "member": "member-1",
    "item": null
  }
] satisfies ExchangeRequest[]
