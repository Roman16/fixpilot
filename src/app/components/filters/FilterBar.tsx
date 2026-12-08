import {ReactNode, useState} from 'react';
import {SlidersHorizontal} from 'lucide-react';
import {Button} from '@/app/components/ui/Button/Button';
import {FilterPanel} from './FilterPanel';
import styles from './filterBar.module.scss';

interface FilterBarProps {
    /** filter controls: inline on desktop, inside the panel on mobile */
    controls: ReactNode;
    activeCount: number;
    onReset: () => void;
}

export const FilterBar = ({controls, activeCount, onReset}: FilterBarProps) => {
    const [open, setOpen] = useState(false);

    return (
        <div className={styles.bar}>
            <div className={styles.controls}>{controls}</div>

            <div className={styles.mobileRow}>
                <Button
                    className={styles.trigger}
                    aria-haspopup="dialog"
                    aria-expanded={open}
                    onClick={() => setOpen(true)}
                >
                    <SlidersHorizontal aria-hidden="true" className={styles.icon}/>
                    Фільтри
                    {activeCount > 0 && (
                        <span className={styles.badge} role="img" aria-label={`Активних фільтрів: ${activeCount}`}>
                            {activeCount}
                        </span>
                    )}
                </Button>
            </div>

            {open && (
                <FilterPanel
                    canReset={activeCount > 0}
                    onReset={onReset}
                    onClose={() => setOpen(false)}
                >
                    {controls}
                </FilterPanel>
            )}
        </div>
    );
};
