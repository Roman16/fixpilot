#!/usr/bin/env bash
# Executable acceptance checks for specs/003-list-filters (criteria tagged [S], AC15-AC23).
# Usage: npm run check:filters            # fast static checks
#        npm run check:filters -- --full  # + tsc, build, eslint baseline
# Read-only: this script never writes to src/.
set -u
export LC_ALL=C

ESLINT_BASELINE=41   # plan step 0: pre-existing eslint errors
FULL=0
[[ "${1:-}" == "--full" ]] && FULL=1

cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 2
[[ -d src ]] || { echo "run from the repo root"; exit 2; }

PASS=0
FAIL=0
TMPD=$(mktemp -d)
trap 'rm -rf "$TMPD"' EXIT

ok()  { PASS=$((PASS+1)); echo "PASS [$1] $2"; }
bad() {
  FAIL=$((FAIL+1)); echo "FAIL [$1] $2"
  if [[ -n "${3:-}" ]]; then printf '%s\n' "$3" | head -n "${MAXLINES:-6}" | sed 's/^/        /'; fi
}
expect_empty() { if [[ -z "$3" ]]; then ok "$1" "$2"; else bad "$1" "$2" "$3"; fi; }
has() {  # ID NAME FILE ERE
  if [[ ! -f "$3" ]]; then bad "$1" "$2" "missing file: $3"; return; fi
  if grep -qE -- "$4" "$3"; then ok "$1" "$2"; else bad "$1" "$2" "$3: pattern not found: $4"; fi
}
has_fixed() {  # ID NAME FILE STRING
  if [[ ! -f "$3" ]]; then bad "$1" "$2" "missing file: $3"; return; fi
  if grep -qF -- "$4" "$3"; then ok "$1" "$2"; else bad "$1" "$2" "$3: string not found: $4"; fi
}
# has_in_dir ID NAME DIR STRING  -> fixed string found in some tsx/ts file under DIR (DIR must exist)
has_in_dir() {
  if [[ ! -d "$3" ]]; then bad "$1" "$2" "missing dir: $3"; return; fi
  if grep -rqF --include='*.tsx' --include='*.ts' -- "$4" "$3"; then ok "$1" "$2"
  else bad "$1" "$2" "not found in $3: $4"; fi
}
# lacks_in ID NAME ERE PATH...  -> every path must exist, and none may match
lacks_in() {
  local id=$1 name=$2 re=$3; shift 3
  local p
  for p in "$@"; do [[ -e "$p" ]] || { bad "$id" "$name" "missing path: $p"; return; }; done
  local m; m=$(grep -rnE --include='*.tsx' --include='*.ts' -- "$re" "$@" 2>/dev/null)
  if [[ -z "$m" ]]; then ok "$id" "$name"; else bad "$id" "$name" "$m"; fi
}

FD=src/app/components/filters
ORD="src/app/(protected)/orders/Orders.tsx"
CLI="src/app/(protected)/clients/Clients.tsx"
OSVC=src/services/ordersService.ts
CSVC=src/services/clientsService.ts
OHOOK=src/hooks/orders/useOrdersList.ts
CHOOK=src/hooks/clients/useClientsList.ts
TABLE=src/app/components/ui/Table/Table.tsx

echo "== fast static checks =="

# ---------------------------------------------------------------- AC15
miss=""
for n in FilterBar FilterChip ToggleChip FilterPanel DateRange; do
  [[ -s $FD/$n.tsx ]] || miss="$miss $n.tsx"
  [[ -s $FD/$n.module.scss ]] || miss="$miss $n.module.scss"
done
expect_empty AC15 "filters/{FilterBar,FilterChip,ToggleChip,FilterPanel,DateRange}.tsx + colocated module.scss exist" "${miss# }"
for n in FilterBar FilterChip ToggleChip FilterPanel DateRange; do
  if [[ -s $FD/$n.tsx ]]; then
    has AC15 "$n.tsx exports a component" $FD/$n.tsx "export (default )?(function|const) $n|export default $n|export \{[^}]*$n"
  fi
done

# ---------------------------------------------------------------- AC16
for k in dateFrom dateTo employeeId status; do
  has AC16 "ordersService.ts references $k" $OSVC "\\b$k\\b"
done
has_fixed AC16 "ordersService.ts joins statuses with .join(',')" $OSVC ".join(',')"
for k in visitFrom visitTo noVisitDays inProgress; do
  has AC16 "clientsService.ts references $k" $CSVC "\\b$k\\b"
done
has AC16 "useOrdersList queryKey includes filters" $OHOOK 'queryKey:[[:space:]]*\[[^]]*\bfilters\b'
has AC16 "useClientsList queryKey includes filters" $CHOOK 'queryKey:[[:space:]]*\[[^]]*\bfilters\b'
has AC16 "getOrders accepts filters param" $OSVC 'filters\??:[[:space:]]*IOrdersFilters'
has AC16 "getClients accepts filters param" $CSVC 'filters\??:[[:space:]]*IClientsFilters'
has AC16 "IOrdersFilters declared" src/types/order.d.ts 'IOrdersFilters'
has AC16 "IClientsFilters declared" src/types/client.d.ts 'IClientsFilters'

# ---------------------------------------------------------------- AC17
has AC17 "Orders.tsx uses useEmployeesList" "$ORD" 'useEmployeesList\('
for f in "$ORD" "$CLI"; do
  has AC17 "$(basename "$f") passes toolbar= to Table" "$f" 'toolbar='
  has AC17 "$(basename "$f") passes isFiltered= to Table" "$f" 'isFiltered='
  if [[ -f $f ]]; then
    # the filter-change handler must call setPage(1) inside its own body
    body=$(awk '/(const|function)[[:space:]]+handle[A-Za-z]*Filter[A-Za-z]*/ {on=1; n=0}
                on {print; n++; if (n>=12) on=0}' "$f")
    if printf '%s\n' "$body" | grep -qE 'setPage\(1\)'; then ok AC17 "$(basename "$f") filter-change handler calls setPage(1)"
    else bad AC17 "$(basename "$f") filter-change handler calls setPage(1)" "no handle*Filter* handler with setPage(1) found"; fi
  fi
done

# ---------------------------------------------------------------- AC18
# Pages may READ the pre-existing ?vehicleId via useSearchParams; they must not WRITE the URL.
URLWRITE='useRouter|router\.(push|replace)|history\.(push|replace)State'
URLRE="$URLWRITE|useSearchParams"
lacks_in AC18 "no URL writes in Orders.tsx / Clients.tsx" "$URLWRITE" "$ORD" "$CLI"
if [[ -d $FD ]]; then lacks_in AC18 "no URL sync in components/filters/" "$URLRE" $FD
else bad AC18 "no URL sync in components/filters/" "missing dir: $FD"; fi
lacks_in AC18 "no sorting in services/hooks" '\b(sort|sortBy|ordering|orderBy)\b' $OSVC $CSVC $OHOOK $CHOOK
lacks_in AC18 "no filter modal in modals/index.tsx" '[Ff]ilter' src/app/components/modals/index.tsx
if [[ -d $FD ]]; then
  has_in_dir AC18 "FilterPanel renders <Modal locally" $FD "<Modal"
else bad AC18 "FilterPanel renders Modal locally" "missing dir: $FD"; fi

# ---------------------------------------------------------------- AC19
check_str() {  # STRING -> must be present somewhere in filters dir or the two pages
  local s=$1 found=0 p
  for p in "$FD" "$ORD" "$CLI"; do
    [[ -e $p ]] && grep -rqF --include='*.tsx' -- "$s" "$p" 2>/dev/null && found=1
  done
  if [[ $found -eq 1 ]]; then ok AC19 "string present: $s"; else bad AC19 "string present: $s" "not found in filters/, Orders.tsx, Clients.tsx"; fi
}
for s in 'aria-pressed' 'role="group"' 'Статус замовлення' 'Майстер' 'Прибрати фільтр' 'Фільтри' 'Скинути' 'Давно не був' 'В роботі'; do
  check_str "$s"
done
has_fixed AC19 "Table has 'Скинути фільтри' (empty-state action)" $TABLE 'Скинути фільтри'
if [[ -f $FD/ToggleChip.tsx ]]; then
  if grep -q '<button' $FD/ToggleChip.tsx && grep -q 'aria-pressed=' $FD/ToggleChip.tsx; then ok AC19 "ToggleChip is <button aria-pressed=...>"
  else bad AC19 "ToggleChip is <button aria-pressed=...>" "need both <button and aria-pressed="; fi
fi
has AC19 "DateRange has visible 'Від' and 'До' labels" $FD/DateRange.tsx 'Від'
has AC19 "DateRange has 'До' label" $FD/DateRange.tsx '>[[:space:]]*До|"До"|label="До"|'"'До'"
has AC19 "Orders.tsx master Select has ariaLabel Майстер" "$ORD" 'ariaLabel=["{]+[[:space:]]*["'"'"']?Майстер'

# ---------------------------------------------------------------- AC20
if [[ -d $FD ]]; then
  scss=$(find $FD -name '*.scss' | sort)
else
  scss=""
fi
if [[ -z "$scss" ]]; then
  bad AC20 "filter SCSS files exist" "no *.scss under $FD"
else
  allscss=$(for f in $scss; do cat "$f"; done)
  if grep -qF 'var(--touch-target)' <<<"$allscss"; then ok AC20 "filter SCSS uses var(--touch-target)"; else bad AC20 "filter SCSS uses var(--touch-target)"; fi
  if grep -qE '@include[[:space:]]+mobile' <<<"$allscss"; then ok AC20 "filter SCSS uses @include mobile"; else bad AC20 "filter SCSS uses @include mobile"; fi
  expect_empty AC20 "filter SCSS has no hardcoded colors" "$(grep -nE '#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(|oklch\(|oklab\(' $scss)"
  expect_empty AC20 "filter SCSS has no numeric font-size/border-radius/z-index" \
    "$(grep -nE '(font-size|border-radius|z-index):[[:space:]]*[0-9]' $scss | grep -v 'border-radius:[[:space:]]*50%')"
  expect_empty AC20 "filter SCSS declares no sub-13px font-size" "$(grep -nE 'font-size:[[:space:]]*(1[0-2]|[0-9])(\.[0-9]+)?px' $scss)"
fi
if [[ -f scripts/check-redesign.sh ]]; then
  out=$(bash scripts/check-redesign.sh 2>&1)
  rf=$(printf '%s\n' "$out" | grep -E '^FAIL \[AC[456]\]')
  if printf '%s\n' "$out" | grep -qE '^PASS \[AC[456]\]'; then
    expect_empty AC20 "check:redesign AC4-AC6 still pass" "$rf"
  else bad AC20 "check:redesign AC4-AC6 still pass" "no AC4-AC6 results from check-redesign.sh"; fi
else bad AC20 "check:redesign AC4-AC6 still pass" "scripts/check-redesign.sh missing"; fi

# ---------------------------------------------------------------- AC21
has AC21 "Table.tsx declares toolbar?:" $TABLE 'toolbar\?[[:space:]]*:'
has AC21 "Table.tsx declares isFiltered?:" $TABLE 'isFiltered\?[[:space:]]*:'
has_fixed AC21 "Table.tsx contains 'Скинути фільтри'" $TABLE 'Скинути фільтри'
has AC21 "Table.tsx renders the toolbar" $TABLE '\{[[:space:]]*toolbar[[:space:]]*\}'

# ---------------------------------------------------------------- AC22
if [[ -f package.json ]]; then
  expect_empty AC22 "package.json has no jest|vitest|playwright|@testing-library" \
    "$(grep -nE 'jest|vitest|playwright|@testing-library' package.json)"
  has AC22 "package.json has check:filters script" package.json '"check:filters"[[:space:]]*:[[:space:]]*"bash scripts/check-filters\.sh"'
else bad AC22 "package.json exists" "missing"; fi

# ---------------------------------------------------------------- AC23
if [[ $FULL -eq 1 ]]; then
  echo "== full checks =="
  if npx tsc --noEmit >"$TMPD/tsc.out" 2>&1; then ok AC23 "npx tsc --noEmit exits 0"
  else bad AC23 "npx tsc --noEmit exits 0" "$(cat "$TMPD/tsc.out")"; fi
  if npm run build >"$TMPD/build.out" 2>&1; then ok AC23 "npm run build exits 0"
  else bad AC23 "npm run build exits 0" "$(tail -n 20 "$TMPD/build.out")"; fi
  npx eslint . -f json >"$TMPD/eslint.json" 2>"$TMPD/eslint.err"
  errs=$(node -e 'try{const r=JSON.parse(require("fs").readFileSync(process.argv[1],"utf8"));console.log(r.reduce((a,f)=>a+f.errorCount,0))}catch(e){console.log("ERR")}' "$TMPD/eslint.json")
  if [[ "$errs" == "ERR" ]]; then bad AC23 "eslint produced parsable output" "$(head -n 5 "$TMPD/eslint.err")"
  elif [[ $errs -le $ESLINT_BASELINE ]]; then ok AC23 "eslint errors $errs <= baseline $ESLINT_BASELINE"
  else bad AC23 "eslint errors <= baseline" "$errs > $ESLINT_BASELINE"; fi
else
  echo "(skipped without --full: AC23 tsc, build, eslint baseline)"
fi

echo
echo "== summary: $PASS passed, $FAIL failed =="
[[ $FAIL -eq 0 ]]
