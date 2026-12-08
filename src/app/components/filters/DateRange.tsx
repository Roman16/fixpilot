import {ReactNode} from 'react';
import dayjs from 'dayjs';
import {Input} from '@/app/components/ui/Input/Input';
import {ToggleChip} from './ToggleChip';
import styles from './dateRange.module.scss';

export interface DatePreset {
    label: string;
    from: string;
    to: string;
}

export interface DateRangeValue {
    from?: string;
    to?: string;
}

interface DateRangeProps {
    /** visible caption (above the presets) and accessible name of the group */
    ariaLabel: string;
    /** extra chips shown after the presets */
    children?: ReactNode;
    value: DateRangeValue;
    onChange: (value: DateRangeValue) => void;
    presets?: DatePreset[];
}

const FORMAT = 'YYYY-MM-DD';

/** Preset for the last `days` days including today (browser local date). */
export const lastDaysPreset = (label: string, days: number): DatePreset => ({
    label,
    from: dayjs().subtract(days - 1, 'day').format(FORMAT),
    to: dayjs().format(FORMAT),
});

export const DateRange = ({ariaLabel, value, onChange, presets = [], children}: DateRangeProps) => {
    const from = value.from ?? '';
    const to = value.to ?? '';

    const handleFrom = (next: string) => {
        // never send an inverted range: a later "from" clears "to"
        onChange({from: next || undefined, to: next && to && next > to ? undefined : (to || undefined)});
    };

    const handleTo = (next: string) => {
        onChange({from: from || undefined, to: next || undefined});
    };

    return (
        <div role="group" aria-label={ariaLabel} className={styles.range}>
            <div className={styles.lead}>
                <span className={styles.caption} aria-hidden="true">{ariaLabel}</span>
                <div className={styles.presets}>
                    {presets.map(p => {
                        const pressed = p.from === from && p.to === to;
                        return (
                            <ToggleChip
                                key={p.label}
                                pressed={pressed}
                                onClick={() => onChange(pressed ? {} : {from: p.from, to: p.to})}
                            >
                                {p.label}
                            </ToggleChip>
                        );
                    })}
                    {children}
                </div>
            </div>
            <div className={styles.inputs}>
                <Input
                    type="date"
                    label="Від"
                    className={styles.field}
                    value={from}
                    onChange={e => handleFrom(e.target.value)}
                />
                <Input
                    type="date"
                    label="До"
                    className={styles.field}
                    value={to}
                    min={from || undefined}
                    onChange={e => handleTo(e.target.value)}
                />
            </div>
        </div>
    );
};
