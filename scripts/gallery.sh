#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
v="${1:?revision}"
PY=${PY:-.geo/bin/python}
if [[ "$v" =~ ^xiasha([0-9]+)$ ]] && ((10#${BASH_REMATCH[1]}>=72)); then
  scripts/study.sh "$v"
  scripts/reference_sky.sh "$v"
  exec "$PY" scripts/sky_book.py "$v" --draft
fi
render_blend() {
  local file=$1
  shift
  blender -b --factory-startup -t 6 "scenes/$file.blend" --python-exit-code 1 -P scripts/render.py -- "$@"
}
render_blend "$v" --samples 6 --width 800 --out "renders/$v" --cameras "Ref 02" "Ref 06" Cover CoverLow Lake Postgrad West
render_blend "$v-explore" --samples 8 --width 960 --out "renders/$v/explore" --indices 36300 39800 46410 47716
e=0
if [[ "$v" =~ ^xiasha([0-9]+)$ ]];then e=$((10#${BASH_REMATCH[1]}));fi
if [[ "$e" -ge 10 || "${FACILITIES:-0}" == 1 ]];then
  render_blend "$v-explore" --samples 20 --width 1120 --out "renders/$v/qa" --cameras SwimInside Swim Towers Field
fi
if [[ "$e" -ge 11 || "${FORECOURT:-0}" == 1 ]];then
  render_blend "$v-explore" --samples 16 --width 1152 --out "renders/$v/qa" --cameras ReadingCorner ArenaStairs Planters
fi
if ((e>=62));then
  render_blend "$v-explore" --samples 22 --width 1440 --out "renders/$v/qa" --cameras WestTouchline WestPress WestCircuit WestBanner WestNorth WestGate WestAisle WestPost EastPost Courts Racquet RainHall EastEleven EastEnd
fi
if ((e>=61));then
  render_blend "$v-explore" --samples 19 --width 1384 --out "renders/$v/qa" --cameras SixReturnRoof StairTurn HighStreet EastGate EastGateBack EastGallery EastFlight EastSlate EastSouth EastBack EastSchool EastNumber EastTen EastNine EastGateRoof
fi
if ((e>=58));then
  render_blend "$v-explore" --samples 21 --width 1440 --out "renders/$v/qa" --cameras CrescentWest RoundFlight RoundTop Sundial WingNorth SixDisk SixLane SixUnder SixEast SixNorth SixRoof SixReturn
fi
if ((e>=57));then
  render_blend "$v-explore" --flowering --samples 32 --width 1440 --out "renders/$v/bloom" --cameras SunflowerStudy DawnBloom PetalStudy LetterLine
fi
if ((e>=55));then
  render_blend "$v-explore" --samples 24 --width 1440 --out "renders/$v/qa" --cameras Xinzhi UpperGate FourthSoffit FourthCourt RearWalk FourthSky FourthHigh BladeDetail LandingFour Zigzag AxialFourth
fi
if ((e>=54));then
  render_blend "$v-explore" --samples 17 --width 1272 --out "renders/$v/qa" --cameras GroveCross GroveGate GroveCut
fi
if ((e>=52));then
  render_blend "$v-explore" --samples 23 --width 1440 --out "renders/$v/qa" --cameras ThirdWest ThirdLanding ThirdLobby ThirdSign ThirdEast ThirdCove ThirdSouth Crescent ThirdNorth ThirdHigh ThirdRoof ThirdPlaza
fi
if ((e>=51));then
  render_blend "$v-explore" --samples 24 --width 1440 --out "renders/$v/qa" --cameras IndoorPlate StarCourt Racks Switchback BikeAisle AnnexDisk
fi
if ((e>=50));then
  render_blend "$v-explore" --samples 26 --width 1440 --out "renders/$v/qa" --cameras XinyiHall UnderSouth UnderNorth SecondBoard SecondDisk SecondAnnex SecondRoof CellWall SecondWest SecondNorth WestFacade SecondSky
fi
if ((e>=49));then
  render_blend "$v-explore" --samples 27 --width 1440 --out "renders/$v/qa" --cameras ShadeWalk GardenBank Florist RillReturn RillCycling
fi
if ((e>=48));then
  render_blend "$v-explore" --samples 26 --width 1536 --out "renders/$v/qa" --cameras Rill NorthRill Hello OverPool Jet SouthTrees FacingSouth LowSpan GardenAerial
fi
if ((e>=47));then
  render_blend "$v-explore" --samples 26 --width 1536 --out "renders/$v/qa" --cameras Blade Iron ShadeSteps LeafWalk
fi
if ((e>=45));then
  render_blend "$v-explore" --samples 26 --width 1536 --out "renders/$v/qa" --cameras OneDriveN OneDriveS OneShade OneWheel OneRow OneGlass
fi
if ((e>=44));then
  render_blend "$v-explore" --samples 26 --width 1536 --out "renders/$v/qa" --cameras OneBoard OneDoor OnePool OneHall OneCourt OneBridge OneLane OneScreen OneSouth OneRoof OneBack
fi
if ((e>=41));then
  render_blend "$v-explore" --samples 26 --width 1536 --out "renders/$v/qa" --cameras ShopWalk ReturnLane Cloister BookSide AirWell
fi
if ((e>=40));then
  render_blend "$v-explore" --samples 26 --width 1536 --out "renders/$v/qa" --cameras Jinsha Junction MorningCycle SeatLane Sidepath Span UpperSpan Cuttings Hedge
fi
if ((e>=39));then
  render_blend "$v-explore" --samples 26 --width 1536 --out "renders/$v/qa" --cameras NoSeven BookShop Press RoundEnd WestEntry Passage Through Well NorthFace Balustrade WestReturn CampusNE
fi
if ((e>=38));then
  render_blend "$v-explore" --samples 22 --width 1440 --out "renders/$v/qa" --cameras AcrossCourt Sedan RoofPlant Columns Stalls
fi
if ((e>=37));then
  render_blend "$v-explore" --samples 22 --width 1440 --out "renders/$v/qa" --cameras Turn Vault Bentgrass YouthLane
fi
if ((e>=36));then
  render_blend "$v-explore" --samples 24 --width 1440 --out "renders/$v/qa" --cameras Youth FanSteps GrassStand Parade WestPortal BlueRoof RampEast ServiceNorth GateStone YouthReturn
fi
if ((e>=35));then
  render_blend "$v-explore" --samples 30 --width 1472 --out "renders/$v/qa" --cameras ClinicBoard ClinicRoof MailInside
fi
if ((e>=34));then
  render_blend "$v-explore" --samples 26 --width 1472 --out "renders/$v/qa" --cameras Postal PostType Hospital MailReturn EastReturn ClinicWard
fi
if ((e>=33));then
  render_blend "$v-explore" --samples 18 --width 1440 --out "renders/$v/qa" --cameras Zhiyuan TwinCrossings Serving
fi
if ((e>=32));then
  render_blend "$v-explore" --samples 22 --width 1440 --out "renders/$v/qa" --cameras Meihua MeihuaType ServiceWest Collectors WenyiOne Portico CanteenBack
fi
if ((e>=31));then
  render_blend "$v-explore" --samples 12 --width 1120 --out "renders/$v/qa" --cameras RampJoin TreeMedian
fi
if ((e>=30));then
  render_blend "$v-explore" --samples 24 --width 1440 --out "renders/$v/qa" --cameras Xinyuan Depot CoachScript XinyuanCourt Faculty8 XinyuanRear
  render_blend "$v-explore" --samples 28 --width 1536 --out "renders/$v/cloud" --weather cloud --cameras CoachRoof
fi
if (( e>=29 ));then
  render_blend "$v-explore" --samples 18 --width 1280 --out "renders/$v/qa" --cameras UrbanNorth HorizonWest HorizonSouth UrbanEast
fi
if (( e>=28 ));then
  render_blend "$v-explore" --samples 26 --width 1440 --out "renders/$v/qa" --cameras Broadcast StudioTower Beyond Wenze EastQuarter District
  render_blend "$v-explore" --samples 30 --width 1440 --out "renders/$v/blue" --weather blue --cameras District
fi
if (( e>=26 ));then
  render_blend "$v-explore" --samples 26 --width 1440 --out "renders/$v/qa" --cameras LeafStreet SlowLane Crosswalk AutumnBack Shopside
  render_blend "$v-explore" --samples 30 --width 1536 --out "renders/$v/cloud" --weather cloud --cameras Autumn
  render_blend "$v-explore" --samples 32 --width 1440 --out "renders/$v/blue" --weather after --cameras LeafStreet
fi
if (( e>=25 ));then
  render_blend "$v-explore" --samples 26 --width 1440 --out "renders/$v/qa" --cameras RoofWater HighStair TopFloor GCluster GReverse GStreet
fi
if (( e>=24 ));then
  render_blend "$v-explore" --samples 25 --width 1536 --out "renders/$v/qa" --cameras NorthStreet Wing4 Rank2 Drying Overtile Eaves4 HighReturn BlueLane
  render_blend "$v-explore" --samples 26 --width 1536 --out "renders/$v/cloud" --weather cloud --cameras House4 Tower32 NorthStreet Rank2
fi
if (( e>=23 ));then
  render_blend "$v-explore" --samples 28 --width 1536 --out "renders/$v/qa" --cameras QuietDoor Chiselled NorthNotch RoofDeck Librarian Oculus RoofEast
  render_blend "$v-explore" --samples 30 --width 1440 --out "renders/$v/cloud" --weather cloud --cameras StacksEast StacksFront StacksRear LibraryType
fi
if (( e>=22 ));then
  render_blend "$v-explore" --samples 26 --width 1440 --out "renders/$v/qa" --cameras Bronze AlongBridge
  render_blend "$v-explore" --samples 42 --width 1440 --out "renders/$v/blue" --weather blue --cameras Evening
  render_blend "$v-explore" --samples 42 --width 1440 --out "renders/$v/cloud" --weather cloud --cameras ForumNorth ForumEast ForumSouth
fi
if (( e>=21 ));then
  render_blend "$v-explore" --samples 28 --width 1440 --out "renders/$v/qa" --cameras Basin Mosaic StepsNorth Ring Crossings
  render_blend "$v-explore" --samples 36 --width 1440 --out "renders/$v/blue" --weather blue --cameras StepsNorth Forum
  render_blend "$v-explore" --samples 48 --width 1440 --out "renders/$v/night" --weather night --cameras Forum Ring
fi
if (( e>=20 ));then
  render_blend "$v-explore" --samples 28 --width 1536 --out "renders/$v/qa" --cameras Monolith RedInk ReverseRock Parterre Welcome
fi
if (( e>=19 ));then
  render_blend "$v-explore" --samples 48 --width 1920 --out "renders/$v/qa" --cameras LetterLine LetterRake
fi
if (( e>=18 ));then
  render_blend "$v-explore" --samples 20 --width 1280 --out "renders/$v/qa" --cameras Interval Between Threshold Parked
fi
if (( e>=17 ));then
  render_blend "$v-explore" --samples 20 --width 1280 --out "renders/$v/qa" --cameras LanTing HillPath Eaves Slope Forum Carving GardenSteps
fi
if (( e>=16 ));then
  render_blend "$v-explore" --samples 32 --width 1536 --out "renders/$v/qa" --cameras HallType House4 Balcony FlatEast Tower32 WenyiRoof
fi
if (( e>=14 ));then
  render_blend "$v-explore" --samples 24 --width 1280 --out "renders/$v/qa" --cameras ArrivalWalk Sail Truss Nameplate ArenaType LibraryType Crest
fi
if (( e>=12 ));then
  mapfile -t aligned < <(PYTHONPATH=scripts "$PY" -c "from studies import models;[print(k) for st in models($e).values() for k in st['cameras']]")
  render_blend "$v-explore" --samples 32 --out "renders/$v/registration" --cameras "${aligned[@]}"
fi
scripts/proofs.sh "$v"
scripts/reverse.sh "$v"
scripts/views.sh "$v"
if ((e>=63));then scripts/preview.sh "$v";fi
if ((e>=65));then scripts/lookdev.sh "$v";fi
"$PY" scripts/report.py "$v"
