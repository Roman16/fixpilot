#!/usr/bin/env bash
# Executable acceptance checks for specs/002-ui-redesign (criteria tagged [S]).
# Usage: npm run check:redesign            # fast static checks
#        npm run check:redesign -- --full  # + tsc, build, eslint baseline, Button typing fixture
# Env:   BASE_SHA=<sha>  base commit for the AC39 diff. AC39 only runs when BASE_SHA is set: it guarded the
#        redesign task against contract changes and is skipped afterwards (later features change services/hooks/types).
# Read-only for src/: this script never writes there.
set -u
export LC_ALL=C

ESLINT_BASELINE=41   # plan step 0 / AC37: pre-existing eslint errors
AC39_ENABLED=0; [[ -n "${BASE_SHA:-}" ]] && AC39_ENABLED=1
BASE_SHA="${BASE_SHA:-HEAD}"
FULL=0
[[ "${1:-}" == "--full" ]] && FULL=1

cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 2
[[ -d src ]] || { echo "run from the repo root"; exit 2; }

PASS=0
FAIL=0
TMPD=""
cleanup() { [[ -n "$TMPD" ]] && rm -rf "$TMPD"; rm -rf .check-redesign-tmp; }
trap cleanup EXIT

ok()  { PASS=$((PASS+1)); echo "PASS [$1] $2"; }
bad() {
  FAIL=$((FAIL+1)); echo "FAIL [$1] $2"
  if [[ -n "${3:-}" ]]; then printf '%s\n' "$3" | head -n "${MAXLINES:-6}" | sed 's/^/        /'; fi
}
# expect_empty ID NAME OUTPUT
expect_empty() { if [[ -z "$3" ]]; then ok "$1" "$2"; else bad "$1" "$2" "$3"; fi; }
# has ID NAME FILE ERE   -> file exists and matches
has() {
  if [[ ! -f "$3" ]]; then bad "$1" "$2" "missing file: $3"; return; fi
  if grep -qE -- "$4" "$3"; then ok "$1" "$2"; else bad "$1" "$2" "$3: pattern not found: $4"; fi
}
# lacks ID NAME FILE ERE -> file exists and does NOT match
lacks() {
  if [[ ! -f "$3" ]]; then bad "$1" "$2" "missing file: $3"; return; fi
  local m; m=$(grep -nE -- "$4" "$3")
  if [[ -z "$m" ]]; then ok "$1" "$2"; else bad "$1" "$2" "$3:
$m"; fi
}
# has_any ID NAME ERE PATH...  -> pattern found somewhere in the given paths
has_any() {
  local id=$1 name=$2 re=$3; shift 3
  if grep -rqE --include='*.tsx' --include='*.ts' -- "$re" "$@" 2>/dev/null; then ok "$id" "$name"
  else bad "$id" "$name" "pattern not found in: $*: $re"; fi
}

TOK=src/styles/_tokens.scss

echo "== fast static checks (base: $BASE_SHA) =="

# ---------------------------------------------------------------- AC1
if [[ ! -f $TOK ]]; then
  bad AC1 "token file exists" "missing $TOK"
else
  ok AC1 "token file exists"
  missing=""
  names="color-bg color-surface-1 color-surface-2 color-surface-3 color-border color-border-strong
color-text-primary color-text-secondary color-text-muted color-accent color-accent-hover color-on-accent
color-success color-warning color-danger color-info color-success-bg color-warning-bg color-danger-bg color-info-bg
color-danger-solid color-overlay radius-sm radius-md radius-lg radius-pill
space-1 space-2 space-3 space-4 space-5 space-6 space-7 space-8 space-9 space-10
font-size-xs font-size-sm font-size-base font-size-lg font-size-xl font-size-2xl font-size-3xl
shadow-1 shadow-2 shadow-3 focus-ring z-sticky z-nav z-dropdown z-modal z-toast touch-target transition-fast"
  for n in $names; do
    grep -qE "^[[:space:]]*--$n[[:space:]]*:" $TOK || missing="$missing --$n"
  done
  for p in line-height font-weight; do
    grep -qE "^[[:space:]]*--$p-[a-z0-9]+[[:space:]]*:" $TOK || missing="$missing --$p-*"
  done
  expect_empty AC1 "all listed tokens defined in _tokens.scss" "${missing# }"

  vals=""
  i=1
  for px in 4 8 12 16 20 24 32 40 48 64; do
    grep -qE "^[[:space:]]*--space-$i[[:space:]]*:[[:space:]]*${px}px" $TOK || vals="$vals space-$i!=${px}px"
    i=$((i+1))
  done
  for pair in xs:13 sm:14 base:15 lg:17 xl:20 2xl:24 3xl:30; do
    grep -qE "^[[:space:]]*--font-size-${pair%%:*}[[:space:]]*:[[:space:]]*${pair##*:}px" $TOK || vals="$vals font-size-${pair%%:*}!=${pair##*:}px"
  done
  grep -qE "^[[:space:]]*--touch-target[[:space:]]*:[[:space:]]*44px" $TOK || vals="$vals touch-target!=44px"
  grep -qiE "^[[:space:]]*--color-accent[[:space:]]*:[[:space:]]*#F08A4B" $TOK || vals="$vals accent!=#F08A4B(decision D3)"
  expect_empty AC1 "token values (space, font-size, touch-target, accent #F08A4B)" "${vals# }"
fi
defs=$(grep -rnE -- '^[[:space:]]*--(color|space|font-size|radius|z|shadow)-[a-zA-Z0-9-]*[[:space:]]*:' src | grep -v "^$TOK:")
expect_empty AC1 "no global token defined outside _tokens.scss" "$defs"
has AC1 "breakpoint mixin 'mobile'"  src/styles/_breakpoints.scss '@mixin[[:space:]]+mobile'
has AC1 "breakpoint mixin 'desktop'" src/styles/_breakpoints.scss '@mixin[[:space:]]+desktop'

# ---------------------------------------------------------------- AC2
gone=""
for p in src/styles/themes src/styles/variables.scss src/store/themeStore.ts; do
  [[ -e $p ]] && gone="$gone $p"
done
tt=$(find src -name 'ThemeToggle*' 2>/dev/null)
expect_empty AC2 "theme files deleted (themes/, variables.scss, themeStore.ts, ThemeToggle)" "${gone# }${tt}"
refs=$(grep -rnE 'themeStore|ThemeToggle|useThemeStore|initTheme|data-theme|prefers-color-scheme' src)
expect_empty AC2 "no theme references in src" "$refs"

# ---------------------------------------------------------------- AC4
undef=$(comm -23 \
  <(grep -rhoE 'var\(--[a-zA-Z0-9-]+' src | sed 's/var(//' | sort -u) \
  <(grep -rhoE '^[[:space:]]*--[a-zA-Z0-9-]+[[:space:]]*:' src | sed -E 's/^[[:space:]]*(--[a-zA-Z0-9-]+).*/\1/' | sort -u))
expect_empty AC4 "no undefined CSS variables" "$undef"
legacy=$(grep -rnE -- '--(color-muted|color-muted-text|color-main-bg|color-block-bg[0-9]?|color-modal-bg|color-field-[a-z-]+|disabled-field-bg|color-table-row-hover|loader-color|color-bg-hover-default-btn|border-radius|text-primary|text-secondary|border-color|bg-secondary|bg-hover|company-logo)([^a-z0-9-]|$)' src)
expect_empty AC4 "no legacy variable names" "$legacy"

# ---------------------------------------------------------------- AC5
colors=$(grep -rnE '#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(|oklch\(|oklab\(' src --include='*.scss' --include='*.tsx' --include='*.ts' \
  | grep -vE 'src/styles/_tokens.scss|src/utils/pdf/|src/app/components/Dashbord/|src/app/components/layout/Header/')
exempt=$(printf '%s\n' "$colors" | grep 'token-exempt')
nonexempt=$(printf '%s\n' "$colors" | grep -v 'token-exempt' | grep -v '^$')
nexempt=$(printf '%s' "$exempt" | grep -c .)
noreason=$(printf '%s\n' "$exempt" | grep 'token-exempt' | grep -vE 'token-exempt:[[:space:]]*[^[:space:]*/]')
MAXLINES=10 expect_empty AC5 "hardcoded colors outside allowlist all carry token-exempt" "$nonexempt"
if [[ $nexempt -le 5 ]]; then ok AC5 "token-exempt lines <= 5 (found $nexempt)"; else bad AC5 "token-exempt lines <= 5" "found $nexempt"; fi
expect_empty AC5 "every token-exempt has a reason (token-exempt: <reason>)" "$noreason"
has AC5 "layout.tsx Toaster uses var(--...)" src/app/layout.tsx 'var\(--'
lacks AC5 "layout.tsx has no hardcoded colors" src/app/layout.tsx '#[0-9a-fA-F]{3,8}\b|rgba?\('

# ---------------------------------------------------------------- AC6
sizes=$(grep -rnE '(font-size|border-radius|z-index):[[:space:]]*[0-9]' src --include='*.scss' | grep -v '_tokens.scss' | grep -v 'border-radius:[[:space:]]*50%')
expect_empty AC6 "no numeric font-size/border-radius/z-index outside _tokens.scss" "$sizes"
tsxsz=$(grep -rnE "fontSize:[[:space:]]*['\"]?[0-9]|zIndex:[[:space:]]*[0-9]" src --include='*.tsx' \
  | grep -vE 'src/utils/pdf/|src/app/components/Dashbord/|src/app/components/layout/Header/|token-exempt')
expect_empty AC6 "no numeric inline fontSize in tsx" "$(printf '%s\n' "$tsxsz" | grep -E 'fontSize')"
if [[ -f $TOK ]]; then
  small=$(awk -F'[:;]' '/^[[:space:]]*--font-size-[a-z0-9]+[[:space:]]*:/ {
      v=$2; gsub(/[[:space:]]/,"",v); n=v+0;
      if (v ~ /rem$/) n=n*16;
      if (n<13) print $0 }' $TOK)
  expect_empty AC6 "no token font-size below 13px" "$small"
fi
subpx=$(grep -rnE 'font-size:[[:space:]]*(1[0-2]|[0-9])(\.[0-9]+)?px' src --include='*.scss' --include='*.tsx' | grep -vE 'src/utils/pdf/|Dashbord/|layout/Header/')
expect_empty AC6 "no font-size under 13px" "$subpx"
has AC6 'layout.tsx has lang="uk"' src/app/layout.tsx 'lang="uk"'
has AC6 "Inter via next/font (decision D5)" src/app/layout.tsx "next/font/google"
has AC6 "Inter imported (decision D5)" src/app/layout.tsx 'Inter'

# ---------------------------------------------------------------- AC8
btn=src/app/components/ui/Button/Button.tsx
if [[ -f $btn ]]; then
  members=$(grep -E '^[[:space:]]*(export[[:space:]]+)?type[[:space:]]+ButtonVariant' $btn | grep -oE "'[a-z]+'" | tr -d "'" | sort | tr '\n' ' ')
  if [[ "$members" == "danger default ghost primary " ]]; then ok AC8 "ButtonVariant = default|primary|ghost|danger"
  else bad AC8 "ButtonVariant = default|primary|ghost|danger" "found: ${members:-none} (line must be single-line union)"; fi
  has AC8 "Button props reference aria-label (icon-only typing)" $btn "aria-label"
else bad AC8 "Button.tsx exists" "missing $btn"; fi

# ---------------------------------------------------------------- AC10 (S part)
pg=src/app/components/ui/Pagination/Pagination.tsx
sel=src/app/components/ui/Select/Select.tsx
has AC10 'Pagination: <nav aria-label="Пагінація">' $pg 'aria-label="Пагінація"'
has AC10 'Pagination: "Попередня сторінка"' $pg 'aria-label="Попередня сторінка"'
has AC10 'Pagination: "Наступна сторінка"'  $pg 'aria-label="Наступна сторінка"'
has AC10 'Pagination: aria-current="page"'  $pg 'aria-current'
has AC10 'Select clear: aria-label="Очистити"' $sel 'aria-label="Очистити"'

# ---------------------------------------------------------------- AC14 (S part)
has AC14 "modalStore.openConfirm accepts options.variant" src/store/modalStore.ts "openConfirm:.*(options|variant)"
has AC14 "modalStore knows 'danger' variant" src/store/modalStore.ts "'danger'"
for pair in "src/app/(protected)/orders/Orders.tsx:1" "src/app/(protected)/clients/Clients.tsx:2" "src/app/(protected)/employees/Employees.tsx:1"; do
  f=${pair%%:*}; want=${pair##*:}
  if [[ ! -f $f ]]; then bad AC14 "$f exists" "missing"; continue; fi
  calls=$(grep -cE 'await[[:space:]]+openConfirm\(' "$f")
  danger=$(grep -cE "variant:[[:space:]]*['\"]danger['\"]" "$f")
  if [[ $calls -ge $want && $danger -ge $calls ]]; then ok AC14 "$(basename $f): $calls delete confirm(s) use variant 'danger'"
  else bad AC14 "$(basename $f): all openConfirm calls pass variant 'danger'" "calls=$calls danger=$danger expected>=$want"; fi
done

# ---------------------------------------------------------------- AC25 (S part)
of=src/app/components/forms/OrderForm/orderForm.module.scss
if [[ -f $of ]]; then
  op=$(awk '
    /\.delete[[:space:]]*\{/ && !inb { inb=1; depth=0 }
    inb { n=gsub(/\{/,"{"); m=gsub(/\}/,"}"); if ($0 ~ /opacity:[[:space:]]*0([[:space:]]*;|[[:space:]]*$)/) print FILENAME":"NR": "$0; depth+=n-m; if (depth<=0) inb=0 }
  ' $of)
  expect_empty AC25 ".delete has no opacity: 0" "$op"
else bad AC25 ".delete has no opacity: 0" "missing $of"; fi
has_any AC25 'delete-row buttons labelled "Видалити рядок"' 'Видалити рядок' src/app/components/forms/OrderForm

# ---------------------------------------------------------------- AC33 (S part)
sh="src/app/share/[token]/share.module.scss"
if [[ -f "$sh" ]]; then
  lacks AC33 "share.module.scss defines no custom properties" "$sh" '^[[:space:]]*--[a-zA-Z0-9-]+[[:space:]]*:'
  lacks AC33 "share.module.scss has no prefers-color-scheme" "$sh" 'prefers-color-scheme'
else bad AC33 "share.module.scss exists" "missing"; fi

# ---------------------------------------------------------------- AC39
if [[ $AC39_ENABLED -eq 1 ]]; then
  chg=$(git diff --name-only "$BASE_SHA" -- backend src/services src/hooks src/types 2>&1)
  untr=$(git ls-files --others --exclude-standard -- src/services src/hooks src/types)
  expect_empty AC39 "no changes in backend/ src/services src/hooks src/types vs $BASE_SHA" "$chg$untr"
else
  echo "SKIP [AC39] set BASE_SHA=<sha> to run (guard for the redesign task only)"
fi

# ---------------------------------------------------------------- supporting static guards for [M] criteria
echo "-- supporting guards for [M] criteria (not counted as [S] criteria) --"
M=src/app/components/ui/Modal/Modal.tsx
has AC12 'Modal role="dialog"'       $M 'role="dialog"'
has AC12 'Modal aria-modal'          $M 'aria-modal'
has AC12 'Modal aria-labelledby'     $M 'aria-labelledby'
has AC12 'Modal close aria-label="Закрити"' $M 'aria-label="Закрити"'
SB=src/app/components/layout/Sidebar/Sidebar.tsx
if [[ -f $SB ]]; then
  lacks AC15 "Sidebar: no <div onClick> (logout must be <button>)" $SB '<div[^>]*onClick'
  lacks AC16 "Sidebar: no burger menu" $SB 'burger|Menu\b'
  has AC15 "Sidebar: logout <button> labelled Вийти" $SB '<button'
fi
has_any AC15 "NavLink sets aria-current" 'aria-current' src/app/components/layout/Sidebar/components
for p in Skeleton EmptyState StatusPill FormError; do
  if [[ -f src/app/components/ui/$p/$p.tsx ]]; then ok AC-prim "ui/$p exists"; else bad AC-prim "ui/$p exists" "missing src/app/components/ui/$p/$p.tsx"; fi
done
has AC-prim 'FormError role="alert"' src/app/components/ui/FormError/FormError.tsx 'role="alert"'
has_any AC21 'status pill: aria-label "Позначити замовлення"' 'Позначити замовлення' src/app
has_any AC21 'status pill: aria-busy' 'aria-busy' src/app
SC="src/app/(protected)/orders/components/StatusCell.tsx"
[[ -f "$SC" ]] && lacks AC21 "StatusCell: no <div onClick>" "$SC" '<div[^>]*onClick|onClick=\{\(e\)'
has AC17 'Table role="table"' src/app/components/ui/Table/Table.tsx 'role="table"'
has AC17 'Table expander aria-expanded' src/app/components/ui/Table/Table.tsx 'aria-expanded'
has AC17 'Table expander aria-controls' src/app/components/ui/Table/Table.tsx 'aria-controls'
has AC18 'Column.mobile option' src/app/components/ui/Table/Table.tsx 'mobile\?:'
has AC20 'Table emptyState/onClearSearch props' src/app/components/ui/Table/Table.tsx 'onClearSearch'
has_any AC29 'Settings tablist' 'role="tablist"' "src/app/(protected)/settings"
has_any AC29 'Settings aria-selected' 'aria-selected' "src/app/(protected)/settings"
has_any AC30 'Employees payout toggle aria-expanded' 'aria-expanded' "src/app/(protected)/employees"
has_any AC23 'OrderForm zod messages' "Оберіть клієнта" src/app/components/forms/OrderForm
has_any AC23 'OrderForm zod messages (vehicle)' "Оберіть транспортний засіб" src/app/components/forms/OrderForm
has_any AC23 'OrderForm zod messages (negative)' "Значення не може бути від'ємним" src/app/components/forms/OrderForm
has_any AC22 'OrderForm sections' "Клієнт і транспорт" src/app/components/forms/OrderForm
has_any AC22 'OrderForm total label' "Разом до сплати" src/app/components/forms/OrderForm
has_any AC24 'Виконано goes through handleSubmit with status completed' "handleSubmit\(.*completed|completed.*handleSubmit" src/app/components/forms/OrderForm
has_any D4 'dirty OrderForm confirms before close (decision D4)' "Закрити без збереження" src/app
for mdl in OrderModal/OrderModal ClientModal/ClientModal EmployeeModal/EmployeeModal VehiclesModal/VehiclesModal; do
  f=src/app/components/modals/$mdl.tsx
  if [[ -f $f ]]; then
    has AC27 "$(basename $f): renders FormError" $f 'FormError'
    lacks AC27 "$(basename $f): no console.error" $f 'console\.error'
  fi
done
LD=src/app/components/Landing/Landing.tsx
if [[ -f $LD ]]; then
  nested=$(awk '/<(Link|a)[ >]/{d=1} d && /<(Button|button)[ >]/{print FILENAME":"NR": "$0} /<\/(Link|a)>/{d=0}' $LD)
  expect_empty AC32 "Landing: no <button> inside <a>/<Link>" "$nested"
fi

# ---------------------------------------------------------------- full mode
if [[ $FULL -eq 1 ]]; then
  echo "== full checks =="
  TMPD=$(mktemp -d)
  if npx tsc --noEmit >"$TMPD/tsc.log" 2>&1; then ok AC35 "npx tsc --noEmit exits 0"
  else bad AC35 "npx tsc --noEmit exits 0" "$(head -n 8 "$TMPD/tsc.log")"; fi

  # AC8: icon-only Button without aria-label must fail tsc; variants must typecheck
  mkdir -p .check-redesign-tmp
  cat > .check-redesign-tmp/tsconfig.json <<'EOF'
{ "extends": "../tsconfig.json",
  "compilerOptions": { "incremental": false, "noEmit": true },
  "include": ["../next-env.d.ts", "./fixture.tsx"] }
EOF
  cat > .check-redesign-tmp/fixture.tsx <<'EOF'
import { Button } from '@/app/components/ui/Button/Button';
export const A = () => (<>
  <Button variant="default">a</Button>
  <Button variant="primary">a</Button>
  <Button variant="ghost">a</Button>
  <Button variant="danger">a</Button>
  <Button iconType="delete" aria-label="Видалити" />
  {/* @ts-expect-error icon-only Button must require aria-label */}
  <Button iconType="delete" />
</>);
EOF
  if npx tsc -p .check-redesign-tmp/tsconfig.json >"$TMPD/fx.log" 2>&1; then ok AC8 "tsc: 4 variants OK, icon-only Button without aria-label is a type error"
  else bad AC8 "tsc: 4 variants OK, icon-only Button without aria-label is a type error" "$(head -n 6 "$TMPD/fx.log")"; fi
  rm -rf .check-redesign-tmp

  if npm run build >"$TMPD/build.log" 2>&1; then ok AC36 "npm run build exits 0"
  else bad AC36 "npm run build exits 0" "$(tail -n 8 "$TMPD/build.log")"; fi

  npx eslint . -f json >"$TMPD/eslint.json" 2>"$TMPD/eslint.err"
  errs=$(node -e 'try{const r=JSON.parse(require("fs").readFileSync(process.argv[1],"utf8"));console.log(r.reduce((a,f)=>a+f.errorCount,0))}catch(e){console.log("ERR")}' "$TMPD/eslint.json")
  if [[ "$errs" == "ERR" ]]; then bad AC37 "eslint produced parsable output" "$(head -n 5 "$TMPD/eslint.err")"
  elif [[ $errs -le $ESLINT_BASELINE ]]; then ok AC37 "eslint errors $errs <= baseline $ESLINT_BASELINE"
  else bad AC37 "eslint errors <= baseline" "$errs > $ESLINT_BASELINE"; fi
else
  echo "(skipped without --full: AC35 tsc, AC36 build, AC37 eslint baseline, AC8 Button typing fixture)"
fi

echo
echo "SUMMARY: $PASS passed, $FAIL failed"
[[ $FAIL -eq 0 ]]
