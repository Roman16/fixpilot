import {useState} from "react";
import clsx from "clsx";
import styles from './sidebar.module.scss'
import {NavLink} from "@/app/components/layout/Sidebar/components/NavLink";

import {
    Users,
    ClipboardList,
    Settings,
    IdCardLanyard,
    LogOut,
    PanelLeftClose,
    PanelLeftOpen,
    ChartNoAxesCombined,
} from "lucide-react";
import ROUTES from "@/config/routes";
import {useMutation} from "@tanstack/react-query";
import authService from "@/services/authService";
import {useRouter} from "next/navigation";

const links = [
    {href: ROUTES.DASHBOARD, label: "Статистика", icon: <ChartNoAxesCombined size={20}/>},
    {href: ROUTES.ORDERS, label: "Замовлення", icon: <ClipboardList size={20}/>},
    {href: ROUTES.CLIENTS, label: "Клієнти", icon: <Users size={20}/>},
    {href: ROUTES.EMPLOYEES, label: "Працівники", icon: <IdCardLanyard size={20}/>},
    {href: ROUTES.SETTINGS, label: "Налаштування", shortLabel: "Опції", icon: <Settings size={20}/>},
];

const STORAGE_KEY = 'sidebar-collapsed';

const Logo = ({sidebar = false}: { sidebar?: boolean }) => (<div className={styles.logo} role="img" aria-label="GarageOS">
    <span className={sidebar ? styles.logoFull : undefined}>Garage<span>OS</span></span>
    {sidebar && <span className={styles.logoShort} aria-hidden="true">G</span>}
</div>);

export const Sidebar = () => {
    const router = useRouter()
    // the sidebar only renders after the profile query, i.e. never on the server: reading storage here is safe
    const [collapsed, setCollapsed] = useState(() =>
        typeof window !== 'undefined' && window.localStorage.getItem(STORAGE_KEY) === '1');

    const toggleCollapsed = () => {
        setCollapsed(prev => {
            window.localStorage.setItem(STORAGE_KEY, prev ? '0' : '1');
            return !prev;
        });
    };

    const {mutate, isPending} = useMutation({
        mutationFn: () => authService.logout(),
        onSuccess: () => {
            router.push(ROUTES.LOGIN)
        }
    });

    return (<>
        {/* desktop */}
        <aside className={clsx(styles.sidebar, {[styles.collapsed]: collapsed})}>
            <Logo sidebar/>

            <nav className={styles.nav} aria-label="Основна навігація">
                {links.map(link => <NavLink key={link.href} {...link}/>)}
            </nav>

            <div className={styles.footer}>
                <button
                    type="button"
                    className={styles.collapse}
                    aria-expanded={!collapsed}
                    aria-label={collapsed ? 'Розгорнути меню' : 'Згорнути меню'}
                    title={collapsed ? 'Розгорнути меню' : 'Згорнути меню'}
                    onClick={toggleCollapsed}
                >
                    <span className={styles.icon} aria-hidden="true">
                        {collapsed ? <PanelLeftOpen size={20}/> : <PanelLeftClose size={20}/>}
                    </span>
                    <span className={styles.text}>Згорнути</span>
                </button>
                <button
                    type="button"
                    className={styles.logout}
                    aria-label="Вийти"
                    title="Вийти"
                    disabled={isPending}
                    onClick={() => mutate()}
                >
                    <span className={styles.icon} aria-hidden="true"><LogOut size={20}/></span>
                    <span className={styles.text}>Вийти</span>
                </button>
            </div>
        </aside>

        {/* mobile */}
        <header className={styles.topbar}>
            <Logo/>

            <button
                type="button"
                className={styles.topbarLogout}
                aria-label="Вийти"
                disabled={isPending}
                onClick={() => mutate()}
            >
                <LogOut size={20} aria-hidden="true"/>
            </button>
        </header>

        <nav className={styles.bottomNav} aria-label="Мобільна навігація">
            {links.map(link => <NavLink key={link.href} variant="bottom" {...link}/>)}
        </nav>
    </>)
}
