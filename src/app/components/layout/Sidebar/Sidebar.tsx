import styles from './sidebar.module.scss'
import {NavLink} from "@/app/components/layout/Sidebar/components/NavLink";

import {
    Users,
    ClipboardList,
    Settings,
    IdCardLanyard,
    LogOut,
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

const Logo = () => (<div className={styles.logo}>
    Garage<span>OS</span>
</div>);

export const Sidebar = () => {
    const router = useRouter()

    const {mutate, isPending} = useMutation({
        mutationFn: () => authService.logout(),
        onSuccess: () => {
            router.push(ROUTES.LOGIN)
        }
    });

    return (<>
        {/* desktop */}
        <aside className={styles.sidebar}>
            <Logo/>

            <nav className={styles.nav} aria-label="Основна навігація">
                {links.map(link => <NavLink key={link.href} {...link}/>)}
            </nav>

            <div className={styles.footer}>
                <button
                    type="button"
                    className={styles.logout}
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
