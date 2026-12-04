# Script for running background fitting jobs for flashggFinalFit
import os, sys
from optparse import OptionParser
from collections import OrderedDict as od

# Import tools
from tools.submissionTools import *
from commonTools import *
from commonObjects import *

def get_options():
  parser = OptionParser()
  # Take inputs from a config file
  parser.add_option('--inputConfig', dest='inputConfig', default='', help="Name of input config file (if specified will ignore other options)")
  parser.add_option('--mode', dest='mode', default='std', help="Which script to run. Options: ['fTestOnly','fTestParallel','bkgPlotsOnly']")
  parser.add_option('--jobOpts', dest='jobOpts', default='', help="Additional options to add to job submission. For Condor separate individual options with a colon (specify all within quotes e.g. \"option_xyz = abc+option_123 = 456\")")
  parser.add_option('--printOnly', dest='printOnly', default=False, action="store_true", help="Dry run: print submission files only") 
  return parser.parse_args()

(opt,args) = get_options()

print("~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~ RUNNING BACKGROUND SCRIPTS ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~")
def leave():
  print("~~~~~~~~~~~~~~~~~~~~~~~~~~~~~ RUNNING BACKGROUND SCRIPTS (END) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~")
  exit(0)

# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Extract options from config file
options = od()
if opt.inputConfig != '':
  if os.path.exists( opt.inputConfig ):

    #copy file to have common name and then import cfg options (dict)
    os.system("cp %s config.py"%opt.inputConfig)
    from config import backgroundScriptCfg
    _cfg = backgroundScriptCfg

    #Extract options
    options['dataFile']     = _cfg['inputWS']
    options['cats']         = _cfg['cats']
    options['catOffset']    = _cfg['catOffset']
    options['ext']          = _cfg['ext']
    options['year']         = _cfg['year']
    options['lumi']         = lumiMap[_cfg['year']]
    options['batch']        = _cfg['batch']
    options['queue']        = _cfg['queue']
    # Optional: shape required of the envelope functions (fTest --monotonic, --monotonicRange)
    options['monotonic']      = _cfg.get('monotonic','none')
    options['monotonicRange'] = _cfg.get('monotonicRange','')

    # Options from command line
    options['mode']                    = opt.mode
    options['jobOpts']                 = opt.jobOpts
    options['printOnly']               = opt.printOnly

    # Delete copy of file
    os.system("rm config.py")

  else:
    print("[ERROR] %s config file does not exist. Leaving..."%opt.inputConfig)
    leave()
else:
  print("[ERROR] Please specify config file to run from. Leaving..."%opt.inputConfig)
  leave()

# Check if mode is allowed in options
if options['mode'] not in ['fTestParallel']:
  print(" --> [ERROR] mode %s is not allowed. The only current supported mode is: [fTestParallel]. Leaving..."%options['mode'])
  print("~~~~~~~~~~~~~~~~~~~~~~~~~~~~~ RUNNING BACKGROUND SCRIPTS (END) ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~")
  sys.exit(1)

# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# If cat == auto: extract list of categories from datafile
if options['cats'] == 'auto':
  options['cats'] = extractListOfCatsFromData(options['dataFile'])
options['nCats'] = len(options['cats'].split(","))

# Check the monotonic option: one value for all categories, or a dict {category: value} (missing categories: none)
monotonicValues = ['none','falling','rising','either']
_mono = options['monotonic'] if isinstance(options['monotonic'],dict) else {'all':options['monotonic']}
for _k,_v in _mono.items():
  if _v not in monotonicValues:
    print(" --> [ERROR] monotonic: unknown value '%s' (allowed: %s). Leaving..."%(_v,", ".join(monotonicValues)))
    sys.exit(1)
  if isinstance(options['monotonic'],dict) and _k not in options['cats'].split(","):
    print(" --> [ERROR] monotonic: category %s is not in the list of categories. Leaving..."%_k)
    sys.exit(1)

# Add dummy entries for procs and signalFitWSFile (used in old plotting script)
options['signalFitWSFile'] = 'none'
options['procs'] = 'none'
if options['year'] == 'combined': options['year'] = 'all'

# Print info to user
print(" --> Input data file: %s"%options['dataFile'])
print(" --> Categories: %s"%options['cats'])
print(" --> Extension: %s"%options['ext'])
print(" --> Category offset: %g"%options['catOffset'])
print(" --> Year: %s ::: Corresponds to intLumi = %s fb^-1"%(options['year'],options['lumi']))
if options['monotonic'] != 'none': print(" --> Envelope shape requirement (monotonic): %s%s"%(options['monotonic'],", checked on [%s]"%options['monotonicRange'] if options['monotonicRange'] else ""))
print("")
print(" --> Job information:")
print("     * Batch: %s"%options['batch'])
print("     * Queue: %s"%options['queue'])
print("")
if options['mode'] == "fTestParallel": print(" --> Running background fTest (in parallel)...")
print(" ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~")

# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Make directory to store job scripts and output
if not os.path.isdir("%s/outdir_%s"%(bwd__,options['ext'])): os.system("mkdir %s/outdir_%s"%(bwd__,options['ext']))

# Write submission files: style depends on batch system
writeSubFiles(options)
print("  --> Finished writing submission scripts")

# Submit scripts to batch system
if not options['printOnly']:
  submitFiles(options)
else:
  print("  --> Running with printOnly option. Will not submit scripts")

# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
leave()
