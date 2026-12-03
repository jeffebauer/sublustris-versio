#!/bin/bash
# iv_meter_cold: a checkout's cold Renderer + the limiter meter (its gain and the leveler's per block, to IV_METER_OUT).
# usage: IV_MEASURE_DIR=<scratch> build_meter.sh <checkout with build-cold built>   (spike.py runs IV_MEASURE_DIR/iv_meter_cold)
WT=${1:?checkout}; S=${IV_MEASURE_DIR:?scratch dir}
set -e
python3 - $WT/host/render/main.cpp $S/meter_cold.cpp <<'PY'
import sys
src=open(sys.argv[1]).read()
src=src.replace('#include "dsp/Engine.h"','#include "dsp/Engine.h"\n#include <cstdio>\nstatic std::FILE* gMeter = nullptr;\nstatic void ivMeter(iv::Engine& e){ if(!gMeter){ const char* p=std::getenv("IV_METER_OUT"); if(!p) return; gMeter=std::fopen(p,"wb"); } float v[2]={e.limiterGain(), e.limiter_.leveler_.gain_}; std::fwrite(v,4,2,gMeter);}\n',1)
old='engine.process(srcL.data() + pos, srcR.data() + pos, out.channels[0].data() + pos, dstR + pos, n);'
assert src.count(old)==1
src=src.replace(old, old+' ivMeter(engine);')
src=src.replace('return 0;\n}\n\n} // namespace','if (gMeter) std::fflush(gMeter);\n    return 0;\n}\n\n} // namespace',1)
open(sys.argv[2],'w').write(src)
PY
clang++ -std=c++17 -O2 -fno-access-control -DIV_COLD_DIFFUSE=1 -I$WT/core -I$WT/host/common -I$WT/host/render $S/meter_cold.cpp $WT/build-cold/libiv_host_common.a $WT/build-cold/libiv_core.a -o $S/iv_meter_cold
echo built
