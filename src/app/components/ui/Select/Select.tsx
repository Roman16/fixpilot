import React, {
    useState,
    useRef,
    useEffect,
    useCallback,
    useId
} from 'react';
import clsx from 'clsx';
import {X} from 'lucide-react';
import styles from './select.module.scss';
import {Input} from '../Input/Input';

interface BaseOption {
    label: string;
    value: string;
}

export type Option<T = unknown> = BaseOption & T;

interface SelectProps<T> {
    label?: string;
    placeholder?: string;
    searchable?: boolean;
    options?: Array<Option<T>>;
    onChange: (value: string, opt: Option<T>) => void;
    className?: string;
    value?: string | null | undefined;
    optionRender?: (option: Option<T>) => React.ReactNode;
    onInputChange?: (text: string) => void;
    disabled?: boolean;
    clearable?: boolean;
    onClear?: () => void;
    error?: string;
    /** accessible name when there is no visible label */
    ariaLabel?: string;
}

export function Select<T = unknown>({
                                        label,
                                        placeholder,
                                        searchable,
                                        options = [],
                                        className,
                                        value,
                                        disabled,
                                        onChange,
                                        optionRender,
                                        onInputChange,
                                        clearable,
                                        onClear,
                                        error,
                                        ariaLabel,
                                    }: SelectProps<T>) {
    const [open, setOpen] = useState(false);
    const [inputValue, setInputValue] = useState("");

    const wrapperRef = useRef<HTMLDivElement>(null);
    const inputRef = useRef<HTMLInputElement>(null);
    const listRef = useRef<HTMLUListElement>(null);

    const baseId = useId();
    const inputId = `${baseId}-input`;
    const listId = `${baseId}-list`;

    const focusOption = (index: number) => {
        const items = listRef.current?.querySelectorAll<HTMLElement>('[role="option"]');
        if (!items || items.length === 0) return;
        const next = Math.max(0, Math.min(index, items.length - 1));
        items[next].focus();
    };

    const closeAndFocusInput = () => {
        setOpen(false);
        inputRef.current?.focus();
    };

    const handleSelect = (newValue: string, opt: Option<T>) => {
        onChange(newValue, opt);
        const newLabel = options.find(i => i.value === newValue)?.label || "";
        setInputValue(newLabel);
        closeAndFocusInput();
    };

    const handleInputChange = (text: string) => {
        setInputValue(text);
        onInputChange?.(text);
        if (!open) setOpen(true);
    };

    const handleClear = (e: React.MouseEvent) => {
        e.stopPropagation();
        setInputValue('');
        onClear?.();
        inputRef.current?.focus();
    };

    const handleInputKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
        if (disabled) return;

        if (e.key === 'Escape') {
            if (open) {
                e.stopPropagation();
                setOpen(false);
            }
            return;
        }

        if (e.key === 'ArrowDown') {
            e.preventDefault();
            if (!open) {
                setOpen(true);
            } else {
                focusOption(0);
            }
            return;
        }

        // Enter/Space toggle the list; in a searchable field Space is a normal character
        if (e.key === 'Enter' || (e.key === ' ' && !searchable)) {
            e.preventDefault();
            setOpen(prev => !prev);
        }
    };

    const handleOptionKeyDown = (
        e: React.KeyboardEvent<HTMLLIElement>,
        index: number,
        opt: Option<T>
    ) => {
        switch (e.key) {
            case 'ArrowDown':
                e.preventDefault();
                focusOption(index + 1);
                break;
            case 'ArrowUp':
                e.preventDefault();
                if (index === 0) {
                    inputRef.current?.focus();
                } else {
                    focusOption(index - 1);
                }
                break;
            case 'Enter':
            case ' ':
                e.preventDefault();
                handleSelect(opt.value, opt);
                break;
            case 'Escape':
                e.preventDefault();
                e.stopPropagation();
                closeAndFocusInput();
                break;
        }
    };

    const handleClickOutside = useCallback((e: MouseEvent) => {
        if (!wrapperRef.current) return;
        if (!wrapperRef.current.contains(e.target as Node)) {
            setOpen(false);
        }
    }, []);

    useEffect(() => {
        document.addEventListener('mousedown', handleClickOutside);
        return () => document.removeEventListener('mousedown', handleClickOutside);
    }, [handleClickOutside]);

    useEffect(() => {
        const activeOption = options.find(i => i.value === value);

        if (activeOption) {
            setInputValue(activeOption.label);
        } else {
            if (value === null || value === undefined) {
                setInputValue('');
            } else {
                setInputValue(value);
            }
        }
    }, [value, options]);

    return (
      <div
        ref={wrapperRef}
        className={clsx(styles.wrapper, className)}
        onBlur={(e) => {
            // close when focus leaves the whole control (Tab away)
            if (!wrapperRef.current?.contains(e.relatedTarget as Node | null)) setOpen(false);
        }}
      >
          {label && <label htmlFor={inputId} className={styles.label}>{label}</label>}

          <div className={styles.fieldContainer}>
              <Input
                ref={inputRef}
                id={inputId}
                autoComplete="off"
                value={inputValue}
                placeholder={placeholder}
                readOnly={!searchable}
                aria-label={label ? undefined : ariaLabel}
                role="combobox"
                aria-haspopup="listbox"
                aria-expanded={open}
                aria-controls={listId}
                error={error}
                onClick={() => !disabled && setOpen(prev => !prev)}
                onKeyDown={handleInputKeyDown}
                onChange={e => handleInputChange(e.target.value)}
                disabled={disabled}
              />

              {clearable && inputValue && !disabled && (
                <button
                  type="button"
                  className={styles.clearBtn}
                  aria-label="Очистити"
                  onClick={handleClear}
                >
                    <X aria-hidden="true"/>
                </button>
              )}

              <ul
                ref={listRef}
                id={listId}
                role="listbox"
                aria-label={label ?? ariaLabel}
                className={clsx(styles.dropdown, {[styles.open]: open})}
              >
                  {options.map((opt: Option<T>, index) => (
                    <li
                      key={opt.value}
                      role="option"
                      tabIndex={-1}
                      aria-selected={opt.value === value}
                      onClick={() => handleSelect(opt.value, opt)}
                      onKeyDown={(e) => handleOptionKeyDown(e, index, opt)}
                    >
                        {optionRender ? optionRender(opt) : opt.label}
                    </li>
                  ))}
              </ul>
          </div>
      </div>
    );
}
