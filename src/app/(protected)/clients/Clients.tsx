"use client"

import {Column, Table} from "@/app/components/ui/Table/Table";
import {Button} from "@/app/components/ui";
import tableStyles from "@/app/components/ui/Table/table.module.scss";
import {useModalStore} from "@/store/modalStore";
import {IClient, IClientsFilters} from "@/types/client";
import {Price} from "@/app/components/ui/Price/Price";
import dayjs from 'dayjs';
import {useState} from "react";
import {useClientsList} from "@/hooks/clients/useClientsList";
import {useClientsMutations} from "@/hooks/clients/useClientsMutations";
import {Vehicles} from "@/app/(protected)/clients/components/Vehicles";
import styles from "./clients.module.scss";
import {Users} from "lucide-react";
import {DateRange, DateRangeValue, FilterBar, FilterGroup, ToggleChip, lastDaysPreset} from "@/app/components/filters";

const NO_VISIT_DAYS = 90;
const EMPTY_FILTERS: IClientsFilters = {};


export const Clients = () => {
    const [page, setPage] = useState(1);
    const [limit, setLimit] = useState(20);
    const [search, setSearch] = useState("");
    const [filters, setFilters] = useState<IClientsFilters>(EMPTY_FILTERS);

    const [deletingId, setDeletingId] = useState<string | null>(null);
    const [deletingVehicleId, setDeletingVehicleId] = useState<string | null>(null);

    const openModal = useModalStore(state => state.openModal);
    const openConfirm = useModalStore(state => state.openConfirm);

    const {deleteClient, deleteVehicle} = useClientsMutations();
    const {data, isLoading, isFetching} = useClientsList(page, limit, search, filters);

    const pagination = data?.pagination;
    const clients = data?.data ?? [];

    const handleDelete = async (id: string | undefined) => {
        const confirmed = await openConfirm(<>Ви впевнені, що хочете видалити клієнта? <br/> Всі замовлення на даного клієнта будуть видалені!</>, {variant: 'danger', confirmText: 'Видалити'});

        if (confirmed && id) {
            setDeletingId(id);
            try {
                await deleteClient.mutateAsync(id);
            } finally {
                setDeletingId(null);
            }
        }
    };

    const handleDeleteVehicle = async (data: { clientId: string, vehicleId: string }) => {
        const confirmed = await openConfirm(<>Ви впевнені, що хочете видалити транспортний засіб? <br/> Всі замовлення на даний транспортний засіб будуть видалені!</>, {variant: 'danger', confirmText: 'Видалити'});

        if (confirmed) {
            setDeletingVehicleId(data.vehicleId);
            try {
                await deleteVehicle.mutateAsync(data)
            } finally {
                setDeletingVehicleId(null);
            }
        }
    }

    const handleEdit = (client?: IClient) => {
        openModal('clientModal', client)
    }

    const handleSearch = (value: string) => {
        setSearch(value)
        setPage(1)
    }

    const handleFiltersChange = (next: IClientsFilters) => {
        setFilters(next)
        setPage(1)
    }

    const handleResetAll = () => {
        setSearch('')
        setFilters(EMPTY_FILTERS)
        setPage(1)
    }

    // the range and "давно не був" are mutually exclusive: setting one clears the other
    const handleVisitRangeChange = ({from, to}: DateRangeValue) => {
        handleFiltersChange({...filters, visitFrom: from, visitTo: to, noVisitDays: undefined});
    }

    const toggleNoVisit = () => {
        handleFiltersChange({
            ...filters,
            visitFrom: undefined,
            visitTo: undefined,
            noVisitDays: filters.noVisitDays ? undefined : NO_VISIT_DAYS,
        });
    }

    const toggleHasDebt = () => {
        handleFiltersChange({...filters, hasDebt: filters.hasDebt ? undefined : true});
    }

    const toggleInProgress = () => {
        handleFiltersChange({...filters, inProgress: filters.inProgress ? undefined : true});
    }

    const hasRange = !!(filters.visitFrom || filters.visitTo);
    const hasNoVisit = !!filters.noVisitDays;
    const hasInProgress = !!filters.inProgress;
    const hasDebtFilter = !!filters.hasDebt;
    const activeCount = Number(hasRange || hasNoVisit) + Number(hasInProgress) + Number(hasDebtFilter);

    const visitPresets = [
        lastDaysPreset('30 днів', 30),
        lastDaysPreset('90 днів', 90),
    ];

    const filterControls = (<>
        <DateRange
            ariaLabel="Останній візит"
            value={{from: filters.visitFrom, to: filters.visitTo}}
            onChange={handleVisitRangeChange}
            presets={visitPresets}
        >
            <ToggleChip pressed={hasNoVisit} onClick={toggleNoVisit}>Давно не був ({NO_VISIT_DAYS}+ днів)</ToggleChip>
        </DateRange>
        <FilterGroup label="Замовлення">
            <ToggleChip pressed={hasInProgress} onClick={toggleInProgress}>В роботі</ToggleChip>
            <ToggleChip pressed={hasDebtFilter} onClick={toggleHasDebt}>З боргом</ToggleChip>
        </FilterGroup>
    </>);

    const columns: Column<IClient>[] = [
        {
            key: 'name',
            label: 'Ім’я',
            minWidth: '200px',
            mobile: 'title',
        },
        {
            key: 'phone',
            label: 'Телефон',
            minWidth: '200px',
            mobile: 'subtitle',
        },
        {
            key: 'visitAt',
            label: 'Останній візит',
            width: '200px',
            minWidth: '150px',
            render: (value: string) => value ? dayjs(value).format('DD.MM.YYYY') : '—'
        },
        {
            key: 'debt',
            label: 'Борг',
            width: '130px',
            minWidth: '110px',
            align: 'right',
            render: (value?: number) => value ? <b className={styles.debt}><Price value={value}/></b> : '—'
        },
        {
            key: 'comment',
            label: 'Коментар',
            mobile: 'hidden',
            width: '400px',
            minWidth: '200px',
        },
        {
            key: 'vehicles',
            label: 'ТЗ',
            width: '60px',
            align: 'center',
            render: (arr) => <div className={styles.vehicles} aria-label={`Транспортних засобів: ${arr.length}`}>{arr.length}</div>
        },
        {
            key: 'actions',
            width: '120px',
            minWidth: '120px',
            render: (_: any, row?: IClient) => <div className={tableStyles.actionsCol}>
                <Button
                    iconType={'edit'}
                    aria-label={'Редагувати клієнта'}
                    onClick={(e) => {
                        e.stopPropagation()
                        handleEdit(row)
                    }}
                    disabled={deletingId === row?.id}
                />
                <Button
                    iconType={'delete'}
                    aria-label={'Видалити клієнта'}
                    isLoading={deletingId === row?.id}
                    onClick={(e) => {
                        e.stopPropagation()
                        row?.id && handleDelete(row.id)
                    }}
                />
            </div>
        },
    ]

    return (<>
        <Table<IClient>
            columns={columns}
            data={clients}
            rowKey={row => row.id ?? ''}
            isLoading={isLoading}
            isFetching={isFetching}
            emptyState={{
                icon: <Users/>,
                title: 'Клієнтів ще немає',
                text: 'Додайте першого клієнта, щоб створювати для нього замовлення.',
                action: <Button variant={'primary'} iconType={'plus'} onClick={() => handleEdit()}>Додати клієнта</Button>
            }}
            toolbar={<FilterBar
                controls={filterControls}
                activeCount={activeCount}
                onReset={() => handleFiltersChange(EMPTY_FILTERS)}
            />}
            isFiltered={activeCount > 0}
            onClearSearch={handleResetAll}
            searchable
            searchPlaceholder={'Пошук клієнтів (ім`я, номер телефону)'}
            onSearch={handleSearch}

            pagination={{
                currentPage: pagination?.page ?? 1,
                totalPages: pagination?.pages ?? 1,
                onPageChange: setPage,
            }}

            expandable={{
                expandOnRowClick: true,
                isRowExpandable: () =>  true,
                renderExpanded: row => (
                    <Vehicles
                        client={row}
                        vehicles={row?.vehicles || []}
                        deletingId={deletingVehicleId}
                        onDelete={(id) => handleDeleteVehicle({
                            clientId: row.id,
                            vehicleId: id
                        })}
                    />
                )
            }}
        />
    </>)
}
