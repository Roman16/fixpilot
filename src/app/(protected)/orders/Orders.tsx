"use client"

import styles from "./orders.module.scss";
import {Column, Table} from "@/app/components/ui/Table/Table";
import {IOrder, IOrdersFilters, OrderStatus, PaymentStatus} from "@/types/order";
import {useModalStore} from "@/store/modalStore";
import {useOrdersList} from "@/hooks/orders/useOrdersList";
import React, {useState} from "react";
import tableStyles from "@/app/components/ui/Table/table.module.scss";
import {Button} from "@/app/components/ui";
import {useOrdersMutations} from "@/hooks/orders/useOrdersMutations";
import dayjs from "dayjs";
import {formatPlate} from "@/utils/helpers";
import {StatusCell} from "@/app/(protected)/orders/components/StatusCell";
import {PaymentCell, paymentMap} from "@/app/(protected)/orders/components/PaymentCell";
import toast from "react-hot-toast";
import {OrderDetails} from "@/app/(protected)/orders/components/OrderDetails";
import {Price} from "@/app/components/ui/Price/Price";
import {useProfile} from "@/hooks/profile/useProfile";
import {pdf} from "@react-pdf/renderer";
import {PdfTemplate} from "@/utils/pdf/PdfTemplate";
import {useSearchParams} from 'next/navigation';
import {ClipboardList} from "lucide-react";
import {useEmployeesList} from "@/hooks/employees/useEmployeesList";
import {Select} from "@/app/components/ui/Select/Select";
import {DateRange, DateRangeValue, FilterBar, FilterGroup, ToggleChip, lastDaysPreset} from "@/app/components/filters";

const STATUS_OPTIONS: { value: OrderStatus, label: string }[] = [
    {value: 'new', label: 'Нове'},
    {value: 'completed', label: 'Виконане'},
    {value: 'archived', label: 'Архів'},
];

const PAYMENT_OPTIONS = (Object.keys(paymentMap) as PaymentStatus[]).map(value => ({value, label: paymentMap[value].text}));

const EMPTY_FILTERS: IOrdersFilters = {statuses: []};



export const Orders = () => {
    const [page, setPage] = useState(1);
    const [limit, setLimit] = useState(20);
    const [search, setSearch] = useState('');
    const [filters, setFilters] = useState<IOrdersFilters>(EMPTY_FILTERS);

    const [deletingId, setDeletingId] = useState<string | null>(null);
    const [updatingId, setUpdatingId] = useState<string | null>(null);

    const openModal = useModalStore(state => state.openModal);
    const openConfirm = useModalStore(state => state.openConfirm);

    const searchParams = useSearchParams();
    const vehicleId = searchParams.get('vehicleId') || '';

    const {deleteOrder, updateOrder, duplicateOrder} = useOrdersMutations();
    const [duplicatingId, setDuplicatingId] = useState<string | null>(null);
    const {data: employeesData} = useEmployeesList();
    const employees = employeesData?.data;

    // a selected master that is no longer in the list would make the API answer 400, so it is ignored
    const employeeMissing = !!(employees && filters.employeeId && !employees.some(e => e.id === filters.employeeId));
    const activeFilters: IOrdersFilters = employeeMissing ? {...filters, employeeId: undefined} : filters;

    const {data, isLoading, isFetching} = useOrdersList(page, limit, search, vehicleId, activeFilters);
    const {data: profile} = useProfile();


    const orders = data?.data || []
    const pagination = data?.pagination;


    const handleDelete = async (id: string) => {
        const confirmed = await openConfirm('Ви впевнені, що хочете видалити замовлення?', {variant: 'danger', confirmText: 'Видалити'});

        if (confirmed) {
            setDeletingId(id);
            try {
                await deleteOrder.mutateAsync(id);
            } finally {
                setDeletingId(null);
            }
        }
    };

    const handleDuplicate = async (order: IOrder) => {
        setDuplicatingId(order.id);
        try {
            const res = await duplicateOrder.mutateAsync(order.id);
            toast.success(`Створено копію: замовлення №${res.data.orderNumber}`);
            // the copy opens for editing: mileage and other details are filled in right away
            openModal('orderModal', res.data);
        } finally {
            setDuplicatingId(null);
        }
    };

    const handleChangeStatus = async (order: IOrder) => {
        setUpdatingId(order.id);

        try {
            await updateOrder.mutateAsync({
                ...order,
                status: 'completed',
                closedAt: dayjs().toISOString(),
            });
        } finally {
            setUpdatingId(null);
        }
    }

    const handleSearch = (value: string) => {
        setSearch(value)
        setPage(1)
    }

    const handleFiltersChange = (next: IOrdersFilters) => {
        setFilters(next)
        setPage(1)
    }

    const handleResetAll = () => {
        setSearch('')
        setFilters(EMPTY_FILTERS)
        setPage(1)
    }

    const toggleStatus = (status: OrderStatus) => {
        const statuses = filters.statuses.includes(status)
            ? filters.statuses.filter(s => s !== status)
            : [...filters.statuses, status];
        handleFiltersChange({...filters, statuses});
    }

    const togglePayment = (payment: PaymentStatus) => {
        const current = filters.payments ?? [];
        const payments = current.includes(payment) ? current.filter(p => p !== payment) : [...current, payment];
        handleFiltersChange({...filters, payments});
    }

    const handlePeriodChange = ({from, to}: DateRangeValue) => {
        handleFiltersChange({...filters, dateFrom: from, dateTo: to});
    }

    const hasPeriod = !!(activeFilters.dateFrom || activeFilters.dateTo);
    const hasStatuses = activeFilters.statuses.length > 0;
    const hasEmployee = !!activeFilters.employeeId;
    const hasPayments = (activeFilters.payments?.length ?? 0) > 0;
    const activeCount = Number(hasStatuses) + Number(hasPayments) + Number(hasPeriod) + Number(hasEmployee);

    const periodPresets = [
        lastDaysPreset('Сьогодні', 1),
        lastDaysPreset('7 днів', 7),
        lastDaysPreset('30 днів', 30),
    ];

    const filterControls = (<>
        <FilterGroup label="Статус замовлення">
            {STATUS_OPTIONS.map(o => (
                <ToggleChip key={o.value} pressed={filters.statuses.includes(o.value)} onClick={() => toggleStatus(o.value)}>
                    {o.label}
                </ToggleChip>
            ))}
        </FilterGroup>
        <FilterGroup label="Оплата">
            {PAYMENT_OPTIONS.map(o => (
                <ToggleChip key={o.value} pressed={(filters.payments ?? []).includes(o.value)} onClick={() => togglePayment(o.value)}>
                    {o.label}
                </ToggleChip>
            ))}
        </FilterGroup>
        <DateRange
            ariaLabel="Період створення"
            value={{from: filters.dateFrom, to: filters.dateTo}}
            onChange={handlePeriodChange}
            presets={periodPresets}
        />
        <FilterGroup label="Майстер">
            <Select
                ariaLabel="Майстер"
                placeholder="Усі майстри"
                clearable
                value={activeFilters.employeeId ?? null}
                options={(employees ?? []).map(e => ({value: e.id, label: e.name}))}
                onChange={value => handleFiltersChange({...filters, employeeId: value})}
                onClear={() => handleFiltersChange({...filters, employeeId: undefined})}
            />
        </FilterGroup>
    </>);

    const handlePrint = async (order: IOrder) => {
        const blob = await pdf(
            <PdfTemplate
                order={{
                    ...order,
                    createdAt: order?.createdAt || dayjs().toString(),
                    orderNumber: order?.orderNumber || 666
                }}
                profile={profile}
            />
        ).toBlob();

        const fileName = `Замовлення_№${order.orderNumber}_${order.vehicle?.brand || ""}-${order.vehicle?.model || ""}_${order.vehicle?.plate || ""}.pdf`;

        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = fileName;
        link.click();
        URL.revokeObjectURL(url);
    }

    const columns: Column<IOrder>[] = [
        {
            key: 'orderNumber',
            label: '№',
            width: '64px',
            minWidth: '64px',
            align: 'center',
            mobile: 'title',
            // the № sign is only shown in the mobile card, where the number is the card title
            render: i => <><span className={styles.numberSign}>№</span>{String(i).padStart(3, '0')}</>
        },
        {
            key: 'client',
            label: 'Клієнт',
            width: '170px',
            minWidth: '140px',
            mobile: 'subtitle',
            render: client => <div className={styles.clientTd}>
                <h4>{client?.name}</h4>
                <p>{client?.phone}</p>
            </div>
        },
        {
            key: 'vehicle',
            label: 'Транспортний засіб',
            minWidth: '170px',
            render: vehicle => <>{vehicle?.brand} - {vehicle?.model}</>
        },
        {
            key: 'plate',
            label: 'Номерний знак',
            width: '150px',
            minWidth: '150px',
            align: 'center',
            render: (_, order) => <div className={styles.plate}>{formatPlate(order?.vehicle?.plate)}</div>
        },
        {
            key: 'mileage',
            label: 'Пробіг',
            width: '100px',
            minWidth: '100px',
            align: 'center',
            mobile: 'hidden',
            render: mileage => mileage ? `${mileage} км` : '—'
        },
        {
            key: 'status',
            label: 'Статус',
            width: '130px',
            minWidth: '130px',
            align: 'center',
            render: (status, order) => <StatusCell
                orderNumber={order.orderNumber}
                isLoading={updatingId === order.id}
                status={status}
                onClick={() => handleChangeStatus(order)}
            />
        },
        {
            key: 'paymentStatus',
            label: 'Оплата',
            width: '130px',
            minWidth: '130px',
            align: 'center',
            render: (_, order) => <PaymentCell
                status={order.paymentStatus}
                orderNumber={order.orderNumber}
                onClick={() => openModal('paymentModal', order)}
            />
        },
        {
            key: 'createdAt',
            label: 'Дата створення',
            width: '115px',
            minWidth: '115px',
            align: 'center',
            render: (value) => dayjs(value).format('DD.MM.YYYY')
        },
        {
            key: 'closedAt',
            label: 'Дата закриття',
            mobile: 'hidden',
            width: '115px',
            minWidth: '115px',
            align: 'center',
            render: (value, order) => order.status !== 'new' ? dayjs(value).format('DD.MM.YYYY') : '—'
        },
        {
            key: 'sum',
            label: 'Сума',
            width: '100px',
            minWidth: '100px',
            align: 'center',
            render: (_, order) => <b><Price value={order.total ?? 0}/></b>
        },
        {
            key: 'actions',
            width: '170px',
            minWidth: '170px',
            render: (_, order) => <div className={tableStyles.actionsCol}>
                <Button
                    iconType={'copy'}
                    aria-label={`Дублювати замовлення №${order.orderNumber}`}
                    isLoading={duplicatingId === order.id}
                    onClick={(e) => {
                        e.stopPropagation()
                        handleDuplicate(order)
                    }}
                />
                <Button
                    iconType={'print'}
                    aria-label={`Друкувати замовлення №${order.orderNumber}`}
                    onClick={(e) => {
                        e.stopPropagation()
                        handlePrint(order)
                    }}
                />
                <Button
                    iconType={'edit'}
                    aria-label={`Редагувати замовлення №${order.orderNumber}`}
                    onClick={(e) => {
                        e.stopPropagation()
                        openModal('orderModal', order)
                    }}
                    disabled={deletingId === order?.id}
                />
                <Button
                    iconType={'delete'}
                    aria-label={`Видалити замовлення №${order.orderNumber}`}
                    isLoading={deletingId === order.id}
                    onClick={(e) => {
                        e.stopPropagation()
                        handleDelete(order.id)
                    }}
                />
            </div>
        },
    ]

    return (<>
        <Table<IOrder>
            columns={columns}
            data={orders}
            rowKey={row => row.id ?? ''}
            isLoading={isLoading}
            isFetching={isFetching}
            emptyState={{
                icon: <ClipboardList/>,
                title: 'Замовлень ще немає',
                text: 'Створіть перше замовлення, щоб почати вести історію ремонтів.',
                action: <Button variant={'primary'} iconType={'plus'} onClick={() => openModal('orderModal')}>Додати замовлення</Button>
            }}
            toolbar={<FilterBar
                controls={filterControls}
                activeCount={activeCount}
                onReset={() => handleFiltersChange(EMPTY_FILTERS)}
            />}
            isFiltered={activeCount > 0}
            onClearSearch={handleResetAll}
            searchable
            searchValue={search}
            onSearch={handleSearch}
            searchPlaceholder={'Пошук замовлень (клієнт, транспортний засіб)'}

            pagination={{
                currentPage: pagination?.page ?? 1,
                totalPages: pagination?.pages ?? 1,
                onPageChange: setPage,
            }}

            expandable={{
                singleExpand: true,
                expandOnRowClick: true,
                isRowExpandable: row => !!row?.works?.length,
                renderExpanded: row => (
                    <OrderDetails
                        order={row}
                    />
                )
            }}
        />
    </>)
}

