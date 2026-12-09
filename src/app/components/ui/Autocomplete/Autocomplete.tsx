'use client';

import React, {useState, useRef, useEffect, useId, ChangeEvent} from 'react';
import clsx from 'clsx';
import styles from './autocomplete.module.scss';
import {Input} from "@/app/components/ui";

interface AutocompleteProps<T> {
    label?: string;
    placeholder?: string;
    value?: string;
    onChange: (value: string) => void;
    suggestions: T[];
    disabled?: boolean;
    openOnFocus?: boolean;
    renderItem?: (item: T) => React.ReactNode;
    getItemValue?: (item: T) => string;
    error?: string;
    /** accessible name when there is no visible label */
    ariaLabel?: string;
}

export const Autocomplete = <T extends any>({
                                                label,
                                                placeholder,
                                                value = '',
                                                onChange,
                                                suggestions,
                                                disabled = false,
                                                openOnFocus = false,
                                                getItemValue,
                                                renderItem,
                                                error,
                                                ariaLabel
                                            }: AutocompleteProps<T>) => {
    const [isOpen, setIsOpen] = useState(false);
    const [activeIndex, setActiveIndex] = useState(-1);
    const listId = useId();
    const wrapperRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        const handleClickOutside = (e: MouseEvent) => {
            if (wrapperRef.current && !wrapperRef.current.contains(e.target as Node)) {
                setIsOpen(false);
            }
        };
        document.addEventListener('mousedown', handleClickOutside);
        return () => document.removeEventListener('mousedown', handleClickOutside);
    }, []);

    const filtered = value
        ? suggestions.filter(item =>
            (getItemValue ? getItemValue(item) : String(item))
                .toLowerCase()
                .includes(value.toLowerCase())
        )
        : suggestions;

    const showList = isOpen && filtered.length > 0;

    const handleSelect = (item: T) => {
        onChange(getItemValue ? getItemValue(item) : String(item));
        setIsOpen(false);
        setActiveIndex(-1);
    };

    const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
        if (e.key === 'Escape' && showList) {
            e.stopPropagation();
            setIsOpen(false);
            setActiveIndex(-1);
        } else if (e.key === 'ArrowDown') {
            e.preventDefault();
            setIsOpen(true);
            setActiveIndex(i => Math.min(i + 1, filtered.length - 1));
        } else if (e.key === 'ArrowUp' && showList) {
            e.preventDefault();
            setActiveIndex(i => Math.max(i - 1, 0));
        } else if (e.key === 'Enter' && showList && activeIndex >= 0 && filtered[activeIndex] !== undefined) {
            e.preventDefault();
            handleSelect(filtered[activeIndex]);
        }
    };

    return (
        <div ref={wrapperRef} className={styles.autocompleteWrapper}>
            <Input
                label={label}
                type="text"
                placeholder={placeholder}
                value={value}
                disabled={disabled}
                className={styles.input}
                autoComplete="off"
                error={error}
                aria-label={label ? undefined : ariaLabel}
                role="combobox"
                aria-autocomplete="list"
                aria-expanded={showList}
                aria-controls={showList ? listId : undefined}
                aria-activedescendant={showList && activeIndex >= 0 ? `${listId}-${activeIndex}` : undefined}
                onKeyDown={handleKeyDown}
                onChange={(e: ChangeEvent<HTMLInputElement>) => {
                    onChange(e.target.value);
                    setIsOpen(true);
                    setActiveIndex(-1);
                }}
                onFocus={() => {
                    if (openOnFocus) setIsOpen(true);
                }}
            />

            {showList && (
                <ul id={listId} role="listbox" className={styles.suggestionsList}>
                    {filtered.map((item, index) => (
                        <li key={getItemValue ? getItemValue(item) : String(item)}
                            id={`${listId}-${index}`}
                            role="option"
                            aria-selected={index === activeIndex}
                            className={clsx({[styles.active]: index === activeIndex})}
                            onMouseDown={() => handleSelect(item)}>
                            {renderItem ? renderItem(item) : (getItemValue ? getItemValue(item) : String(item))}
                        </li>
                    ))}
                </ul>
            )}
        </div>
    );
};
