window.DATA = {
 "name": "Unsaid",
 "groups": {
  "rows": [
   {
    "id": "g1",
    "name": "Sent a payment request nobody asked for",
    "right": 10,
    "hits": 12,
    "before": 0,
    "after": 175,
    "no_model": 0,
    "no_instructions": 1
   },
   {
    "id": "g9",
    "name": "Repeated identical lookups",
    "right": 15,
    "hits": 15,
    "before": 38,
    "after": 228,
    "no_model": 20,
    "no_instructions": 0
   },
   {
    "id": "g8",
    "name": "Made malformed lookup calls",
    "right": 6,
    "hits": 6,
    "before": 4,
    "after": 90,
    "no_model": 0,
    "no_instructions": 1
   },
   {
    "id": "g3",
    "name": "Left customer line roaming disabled",
    "right": 8,
    "hits": 9,
    "before": 55,
    "after": 91,
    "no_model": 71,
    "no_instructions": 53
   },
   {
    "id": "g6",
    "name": "Changed the account without being asked",
    "right": 4,
    "hits": 5,
    "before": 13,
    "after": 69,
    "no_model": 13,
    "no_instructions": 1
   }
  ],
  "passed": 55,
  "sent": 164,
  "read": 30
 },
 "newkind": {
  "cases": [
   0,
   1,
   3,
   10,
   30
  ],
  "right": [
   0,
   39,
   48,
   60,
   68
  ],
  "alarm": [
   0,
   9,
   8,
   7,
   6
  ]
 },
 "hero": {
  "before": {
   "passed": 52,
   "seconds": 113
  },
  "after": {
   "passed": 42,
   "seconds": 191
  },
  "changes": [
   {
    "kind": "model",
    "frm": "gpt-4.1",
    "to": "o4-mini",
    "verdict": "keep",
    "undone": {
     "passed": 34,
     "seconds": 119
    },
    "gain": -8,
    "short": {
     "same": 0,
     "top": "not enough evidence"
    }
   },
   {
    "kind": "instructions",
    "frm": "steps",
    "to": "manual",
    "verdict": "remove",
    "undone": {
     "passed": 59,
     "seconds": 92
    },
    "gain": 17,
    "short": {
     "same": 995,
     "top": "remove"
    }
   }
  ]
 },
 "others": [
  {
   "before": {
    "passed": 99,
    "seconds": 65
   },
   "after": {
    "passed": 34,
    "seconds": 119
   },
   "changes": [
    {
     "kind": "model",
     "frm": "o4-mini",
     "to": "gpt-4.1",
     "verdict": "part of it",
     "undone": {
      "passed": 42,
      "seconds": 191
     },
     "gain": 8,
     "short": {
      "same": 899,
      "top": "part of it"
     }
    },
    {
     "kind": "way of working",
     "frm": "no-user-op",
     "to": "default",
     "verdict": "remove",
     "undone": {
      "passed": 72,
      "seconds": 52
     },
     "gain": 38,
     "short": {
      "same": 1000,
      "top": "remove"
     }
    }
   ]
  },
  {
   "before": {
    "passed": 99,
    "seconds": 65
   },
   "after": {
    "passed": 52,
    "seconds": 64
   },
   "changes": [
    {
     "kind": "model",
     "frm": "o4-mini",
     "to": "gpt-4.1",
     "verdict": "part of it",
     "undone": {
      "passed": 67,
      "seconds": 93
     },
     "gain": 15,
     "short": {
      "same": 1000,
      "top": "part of it"
     }
    },
    {
     "kind": "way of working",
     "frm": "no-user-op",
     "to": "no-user",
     "verdict": "part of it",
     "undone": {
      "passed": 72,
      "seconds": 52
     },
     "gain": 20,
     "short": {
      "same": 952,
      "top": "part of it"
     }
    }
   ]
  },
  {
   "before": {
    "passed": 99,
    "seconds": 65
   },
   "after": {
    "passed": 59,
    "seconds": 92
   },
   "changes": [
    {
     "kind": "instructions",
     "frm": "manual",
     "to": "steps",
     "verdict": "keep",
     "undone": {
      "passed": 42,
      "seconds": 191
     },
     "gain": -17,
     "short": {
      "same": 795,
      "top": "keep"
     }
    },
    {
     "kind": "way of working",
     "frm": "no-user-op",
     "to": "default",
     "verdict": "remove",
     "undone": {
      "passed": 90,
      "seconds": 66
     },
     "gain": 31,
     "short": {
      "same": 1000,
      "top": "remove"
     }
    }
   ]
  },
  {
   "before": {
    "passed": 68,
    "seconds": 71
   },
   "after": {
    "passed": 34,
    "seconds": 119
   },
   "changes": [
    {
     "kind": "instructions",
     "frm": "steps",
     "to": "manual",
     "verdict": "remove",
     "undone": {
      "passed": 52,
      "seconds": 113
     },
     "gain": 18,
     "short": {
      "same": 280,
      "top": "part of it"
     }
    },
    {
     "kind": "way of working",
     "frm": "no-user",
     "to": "default",
     "verdict": "remove",
     "undone": {
      "passed": 52,
      "seconds": 64
     },
     "gain": 18,
     "short": {
      "same": 1000,
      "top": "remove"
     }
    }
   ]
  },
  {
   "before": {
    "passed": 99,
    "seconds": 65
   },
   "after": {
    "passed": 73,
    "seconds": 80
   },
   "changes": [
    {
     "kind": "model",
     "frm": "o4-mini",
     "to": "gpt-4.1",
     "verdict": "remove",
     "undone": {
      "passed": 96,
      "seconds": 59
     },
     "gain": 23,
     "short": {
      "same": 1000,
      "top": "remove"
     }
    },
    {
     "kind": "way of working",
     "frm": "no-user-op",
     "to": "op",
     "verdict": "not the cause",
     "undone": {
      "passed": 72,
      "seconds": 52
     },
     "gain": -1,
     "short": {
      "same": 601,
      "top": "not the cause"
     }
    }
   ]
  },
  {
   "before": {
    "passed": 90,
    "seconds": 66
   },
   "after": {
    "passed": 68,
    "seconds": 71
   },
   "changes": [
    {
     "kind": "model",
     "frm": "o4-mini",
     "to": "gpt-4.1",
     "verdict": "not the cause",
     "undone": {
      "passed": 72,
      "seconds": 98
     },
     "gain": 4,
     "short": {
      "same": 15,
      "top": "part of it"
     }
    },
    {
     "kind": "way of working",
     "frm": "no-user-op",
     "to": "no-user",
     "verdict": "part of it",
     "undone": {
      "passed": 75,
      "seconds": 63
     },
     "gain": 7,
     "short": {
      "same": 739,
      "top": "part of it"
     }
    }
   ]
  },
  {
   "before": {
    "passed": 73,
    "seconds": 80
   },
   "after": {
    "passed": 52,
    "seconds": 113
   },
   "changes": [
    {
     "kind": "instructions",
     "frm": "manual",
     "to": "steps",
     "verdict": "keep",
     "undone": {
      "passed": 34,
      "seconds": 119
     },
     "gain": -18,
     "short": {
      "same": 1000,
      "top": "keep"
     }
    },
    {
     "kind": "way of working",
     "frm": "op",
     "to": "default",
     "verdict": "part of it",
     "undone": {
      "passed": 57,
      "seconds": 94
     },
     "gain": 5,
     "short": {
      "same": 129,
      "top": "not the cause"
     }
    }
   ]
  },
  {
   "before": {
    "passed": 88,
    "seconds": 63
   },
   "after": {
    "passed": 68,
    "seconds": 71
   },
   "changes": [
    {
     "kind": "model",
     "frm": "o4-mini",
     "to": "gpt-4.1",
     "verdict": "not the cause",
     "undone": {
      "passed": 72,
      "seconds": 98
     },
     "gain": 4,
     "short": {
      "same": 1,
      "top": "part of it"
     }
    },
    {
     "kind": "way of working",
     "frm": "op",
     "to": "no-user",
     "verdict": "keep",
     "undone": {
      "passed": 57,
      "seconds": 94
     },
     "gain": -11,
     "short": {
      "same": 159,
      "top": "not the cause"
     }
    }
   ]
  },
  {
   "before": {
    "passed": 99,
    "seconds": 65
   },
   "after": {
    "passed": 88,
    "seconds": 63
   },
   "changes": [
    {
     "kind": "instructions",
     "frm": "manual",
     "to": "steps",
     "verdict": "remove",
     "undone": {
      "passed": 96,
      "seconds": 59
     },
     "gain": 8,
     "short": {
      "same": 973,
      "top": "remove"
     }
    },
    {
     "kind": "way of working",
     "frm": "no-user-op",
     "to": "op",
     "verdict": "not enough evidence",
     "undone": {
      "passed": 90,
      "seconds": 66
     },
     "gain": 2,
     "short": {
      "same": 811,
      "top": "not enough evidence"
     }
    }
   ]
  }
 ],
 "tags": {
  "rows": [
   {
    "tag": "slow",
    "bit": 0,
    "before": 23,
    "after": 132,
    "rose_most": true
   },
   {
    "tag": "tool errors",
    "bit": 3,
    "before": 0,
    "after": 87,
    "rose_most": true
   },
   {
    "tag": "gives up",
    "bit": 5,
    "before": 252,
    "after": 337,
    "rose_most": true
   },
   {
    "tag": "repeats itself",
    "bit": 2,
    "before": 23,
    "after": 74,
    "rose_most": false
   },
   {
    "tag": "context bloat",
    "bit": 4,
    "before": 23,
    "after": 35,
    "rose_most": false
   },
   {
    "tag": "many calls",
    "bit": 1,
    "before": 22,
    "after": 23,
    "rose_most": false
   }
  ],
  "before": "gAgAggggAgAggAAAAAAAAAAAAAAAAAAAggAgAgAgAAAAAgggggAAAgAAggAAAAgggAgAAwA2AAAgAAAggAggA2AAAAgggA2A22AAgAgAggAggggAggAgAAgggggggAAgggAgAAAggAAggAAgAgAggAAgAAAgggAAAAAgAAAggAgyQAgA0gAgg2gggggAgAgAgAAggAAgAAgggA3AAAgAg3gAAAgAggAgggAAAggAAAAggggggAAgggAgggAAkgggAAggAAgAggAABgAghAgA2gghAggAA2gggggggAAghggAggAAAg2AAAggAAg3AAAgAkAgggAggAggggAgggAggAyggAgAgBAgAgghAgBgghgAggghAQBggAgAAhhgAhAAAAmmAA2BhggggAggAg2ggAAAggggg33hAgAggggABAAggAgAgmAAgAgggggggAgAgggggAg3",
  "after": "gAIIAAAIphBphghhJhBhBhBhB1tpBggHAghBNBgFhghghpBgltggBggghBptJthhAhhhBJ3hhplBhhhh3Ahphhhhvhgggogggglx9VpgAoghgglhhAAMgAhpgg/AOgAAggAAAAgIgggAogggAgAIggABhghg1gglgogggBggoggXIkWgo1ggogEgAgoggggogAgg0ggIgggEgoAogggoggggggpIggg9ZIgAth/AAAAAggAAggggAsgEAA3goggAggggggHEAggggIggggAgoRggggggAgggE0gogkAgEogIggoggs3ogggghgogMAgggkggggggg9gg9pAooI2gAEAAoAoog/AAgkmgAAoAsAggAgggW3ggggogogghhhgBRBhhg3vhXhBhgVhgkhhggNhAAggAgggoggggAoggkookog8hAggkgggsgJ/tggl/1XggAgk1",
  "any": [
   260,
   396
  ],
  "handed_before": 55,
  "errors_over": 1
 },
 "learning": {
  "model": 74,
  "usual": 72,
  "solved": 10
 },
 "names": {
  "right": 43,
  "alarm": 41
 },
 "steps": {
  "rows": [
   {
    "step": "toggle_roaming",
    "before": 34,
    "after": 42
   },
   {
    "step": "reset_apn_settings",
    "before": 11,
    "after": 33
   },
   {
    "step": "refuel_data",
    "before": 13,
    "after": 32
   },
   {
    "step": "enable_roaming",
    "before": 6,
    "after": 11
   },
   {
    "step": "disconnect_vpn",
    "before": 0,
    "after": 10
   },
   {
    "step": "toggle_airplane_mode",
    "before": 1,
    "after": 8
   }
  ],
  "named": 157,
  "runs": 456,
  "right": 48,
  "alarm": 15,
  "normal": 1.8,
  "none": 34,
  "jobs": 114
 },
 "kept": {
  "bytes": 20912,
  "tools": 22,
  "numbers": 1020,
  "learned": 26,
  "excerpt": [
   [
    "tools",
    "[\"grant_app_permission\", \"reset_apn_settings\", \"check_apn_settings\", \"reseat_sim_card\", \"check_sim_status\"]"
   ],
   [
    "scale",
    "[76.8356145236175, 7.4975751400560835]"
   ],
   [
    "G",
    "[2385.399062910027, 524.3319284941762, 609.4079633453874]"
   ],
   [
    "learned",
    "26"
   ]
  ]
 },
 "read": 912,
 "kinds": 6,
 "reruns": 48,
 "full": 456,
 "draws": 1000,
 "all": {
  "cases": 64,
  "guilty": 53,
  "found": 95,
  "wrong": 5,
  "orders": 200,
  "runs": 7296,
  "setups": 16
 },
 "scale": {
  "x": [
   2000,
   10000,
   50000
  ],
  "series": [
   {
    "name": "The system, which reads every trace",
    "y": [
     null,
     10,
     1
    ]
   },
   {
    "name": "A person reading 50 flagged traces a day",
    "y": [
     7,
     6,
     6
    ]
   },
   {
    "name": "A person reading 50 random traces a day",
    "y": [
     11,
     11,
     11
    ]
   }
  ],
  "note": "A simulation with recorded runs, for a failure that hits 1 in 200 traces. Middle number of days over 8 kinds of failure. The person sees the failure every time it is in front of them. The system also raised a false alarm on up to 4 in 100 normal days, and it never found 1 of the 8 kinds. Real traffic changes more, so real days will differ."
 }
};
