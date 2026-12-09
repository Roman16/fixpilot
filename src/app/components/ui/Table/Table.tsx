'use client';
import {ReactNode, useEffect, useId, useRef, useState, Fragment, CSSProperties} from 'react';
import styles from './table.module.scss';
import {Pagination} from "@/app/components/ui/Pagination/Pagination";
import {Input} from "@/app/components/ui/Input/Input";
import {Button} from "@/app/components/ui/Button/Button";
import {Skeleton} from "@/app/components/ui/Skeleton/Skeleton";
import {EmptyState} from "@/app/components/ui/EmptyState/EmptyState";
import {ChevronRight, SearchX} from "lucide-react";
import clsx from "clsx";

export type ColumnMobile = 'title' | 'subtitle' | 'field' | 'hidden';

export interface Column<T> {
    key: string;
    label?: string;
    render?: (value: any, row: T) => ReactNode;
    className?: string;
    width?: string;
    minWidth?: string;
    align?: 'left' | 'center' | 'right';
    /**
     * Role of the column in the mobile card layout (< 768px).
     * Default: `field` for labelled columns, and the card footer (actions) for columns without a label.
     */
    mobile?: ColumnMobile;
}

interface TableEmptyState {
    icon?: ReactNode;
    title: string;
    text?: string;
    action?: ReactNode;
}

interface TableProps<T> {
    columns: Column<T>[];
    data: T[];
    rowKey: (row: T) => string | number;
    emptyText?: string;
    /** empty state shown when there is no data and no active search */
    emptyState?: TableEmptyState;
    searchPlaceholder?: string;
    /** first load: skeleton rows/cards are shown while there is no data */
    isLoading?: boolean;
    /** background refetch: data stays visible, a non-blocking indicator is shown */
    isFetching?: boolean;
    searchable?: boolean;
    searchValue?: string;
    onSearch?: (value: string) => void;
    /** called by the "clear search" action of the "nothing found" state (defaults to `onSearch('')`) */
    onClearSearch?: () => void;
    /** filter controls rendered under the search input */
    toolbar?: ReactNode;
    /** filters are active: the "nothing found" state offers to reset filters (via `onClearSearch`) */
    isFiltered?: boolean;
    pagination?: {
        currentPage: number;
        totalPages: number;
        onPageChange: (page: number) => void;
    },
    expandable?: {
        isRowExpandable?: (row: T) => boolean;
        renderExpanded: (row: T) => ReactNode;
        expandOnRowClick?: boolean;
        singleExpand?: boolean;
    }
}

const SKELETON_ROWS = 5;

const getMobileRole = (col: Column<unknown>): ColumnMobile | 'actions' => {
    if (col.mobile) return col.mobile;
    return col.label ? 'field' : 'actions';
};

export function Table<T>({
                             columns,
                             data = [],
                             rowKey,
                             emptyText = 'Немає даних для відображення',
                             emptyState,
                             isLoading = false,
                             isFetching = false,
                             pagination,
                             searchable = false,
                             searchValue = '',
                             searchPlaceholder,
                             onSearch,
                             onClearSearch,
                             toolbar,
                             isFiltered = false,
                             expandable
                         }: TableProps<T>) {

    const tableId = useId();
    const debounceRef = useRef<NodeJS.Timeout | null>(null);

    const [expandedRows, setExpandedRows] = useState<Set<string | number>>(new Set());
    const [query, setQuery] = useState(searchValue);
    const [committedQuery, setCommittedQuery] = useState(searchValue);

    useEffect(() => () => {
        if (debounceRef.current) clearTimeout(debounceRef.current);
    }, []);

    const toggleRow = (key: string | number) => {
        setExpandedRows(prev => {
            const next = new Set(prev);

            if (expandable?.singleExpand) {
                if (next.has(key)) {
                    next.delete(key);
                } else {
                    next.clear();
                    next.add(key);
                }
            } else {
                if (next.has(key)) {
                    next.delete(key);
                } else {
                    next.add(key);
                }
            }

            return next;
        });
    };

    const handleSearch = (value: string) => {
        setQuery(value);

        if (debounceRef.current) {
            clearTimeout(debounceRef.current);
        }

        debounceRef.current = setTimeout(() => {
            setCommittedQuery(value);
            onSearch?.(value);
        }, 500);
    };

    const handleClearSearch = () => {
        if (debounceRef.current) clearTimeout(debounceRef.current);
        setQuery('');
        setCommittedQuery('');

        if (onClearSearch) {
            onClearSearch();
        } else {
            onSearch?.('');
        }
    };

    const colStyle = (col: Column<T>): CSSProperties => ({
        '--col-max': col.width,
        '--col-min': col.minWidth,
    } as CSSProperties);

    const colClass = (col: Column<T>) => clsx(
        col.className,
        col.align === 'center' && styles.center,
        col.align === 'right' && styles.right,
    );

    const mobileClass = (col: Column<T>) => styles[`m_${getMobileRole(col as Column<unknown>)}`];

    const isFirstLoad = isLoading && data.length === 0;
    const isEmpty = !isLoading && data.length === 0;
    const hasSearch = committedQuery.trim().length > 0;

    const renderEmpty = () => {
        if (hasSearch || isFiltered) {
            return (
                <EmptyState
                    icon={<SearchX/>}
                    title="Нічого не знайдено"
                    text={isFiltered ? "Спробуйте змінити пошуковий запит або фільтри." : "Спробуйте змінити пошуковий запит."}
                    action={<Button onClick={handleClearSearch}>{isFiltered ? 'Скинути фільтри' : 'Очистити пошук'}</Button>}
                />
            );
        }

        if (emptyState) return <EmptyState {...emptyState}/>;

        return <div className={styles.emptyRow}>{emptyText}</div>;
    };

    return (
        <div className={styles.tableWrapper}>
            {searchable && <div className={styles.searchBar}>
              <Input
                className={styles.field}
                type="search"
                placeholder={searchPlaceholder}
                aria-label={searchPlaceholder ?? 'Пошук'}
                onChange={(e) => handleSearch(e.target.value)}
                value={query}
                autoComplete="off"
              />
              {toolbar}
            </div>}

            <div className={styles.refetch} role="status" aria-label="Оновлення даних" hidden={!isFetching || isFirstLoad}>
                <span className={styles.refetchBar}/>
            </div>

            <div
                className={styles.table}
                role="table"
                aria-busy={isLoading || isFetching}
                aria-rowcount={data.length}
            >
                <div role="presentation" className={styles.inner}>
                {/* Header */}
                <div role="rowgroup" className={styles.theadGroup}>
                    <div role="row" className={clsx(styles.thead, {
                        [styles.expandableThead]: !!expandable
                    })}>
                        {columns.map((col) => (
                            <div
                                role="columnheader"
                                key={col.key}
                                className={clsx(styles.th, colClass(col))}
                                style={colStyle(col)}
                            >
                                {col.label}
                            </div>
                        ))}
                    </div>
                </div>

                {/* Body */}
                <div role="rowgroup" className={styles.tbody}>
                    {isFirstLoad && Array.from({length: SKELETON_ROWS}).map((_, i) => (
                        <div role="row" className={clsx(styles.trow, styles.skeletonRow)} key={`sk-${i}`}>
                            {expandable && <div role="presentation" className={styles.arrow}/>}
                            {columns.map((col) => (
                                <div
                                    role="cell"
                                    key={col.key}
                                    className={clsx(styles.td, colClass(col), mobileClass(col))}
                                    style={colStyle(col)}
                                    data-label={col.label}
                                >
                                    <Skeleton height={col.label ? 16 : 32} width={col.label ? '70%' : '50%'}/>
                                </div>
                            ))}
                        </div>
                    ))}

                    {isEmpty && (
                        <div role="row" className={styles.emptyWrap}>
                            <div role="cell" className={styles.emptyCell}>
                                {renderEmpty()}
                            </div>
                        </div>
                    )}

                    {!isFirstLoad && data.map((row) => {
                        const key = rowKey(row);
                        const isExpanded = expandedRows.has(key);
                        const canExpand = !!expandable && (expandable.isRowExpandable?.(row) ?? true);
                        const panelId = `${tableId}-panel-${key}`;

                        return (
                            <Fragment key={key}>
                                <div
                                    role="row"
                                    aria-expanded={canExpand ? isExpanded : undefined}
                                    className={clsx(styles.trow, {
                                        [styles.isExpanded]: isExpanded,
                                        [styles.canExpand]: canExpand,
                                    })}
                                    onClick={() => {
                                        if (expandable?.expandOnRowClick && canExpand) {
                                            toggleRow(key);
                                        }
                                    }}
                                >
                                    {expandable && (
                                        <div role="cell" className={styles.arrow}>
                                            {canExpand && (
                                                <button
                                                    type="button"
                                                    className={styles.expander}
                                                    aria-expanded={isExpanded}
                                                    aria-controls={panelId}
                                                    aria-label={isExpanded ? 'Згорнути деталі' : 'Розгорнути деталі'}
                                                    onClick={(e) => {
                                                        e.stopPropagation();
                                                        toggleRow(key);
                                                    }}
                                                >
                                                    <ChevronRight aria-hidden="true"/>
                                                </button>
                                            )}
                                        </div>
                                    )}

                                    {columns.map((col) => (
                                        <div
                                            role="cell"
                                            key={col.key}
                                            className={clsx(styles.td, colClass(col), mobileClass(col))}
                                            style={colStyle(col)}
                                            data-label={col.label}
                                        >
                                            {col.render
                                                ? col.render(row[col.key as keyof T], row)
                                                : String(row[col.key as keyof T] ?? '')
                                            }
                                        </div>
                                    ))}
                                </div>

                                {/* Підтаблиця */}
                                {expandable && isExpanded && (
                                    <div role="row" id={panelId} className={styles.expandedRow}>
                                        <div role="cell" className={styles.expandedCell} aria-colspan={columns.length}>
                                            {expandable.renderExpanded(row)}
                                        </div>
                                    </div>
                                )}
                            </Fragment>
                        );
                    })}
                </div>
                </div>
            </div>

            {pagination && <div className={styles.pagination}><Pagination {...pagination}/></div>}
        </div>
    );
}
