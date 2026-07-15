import styles from './FullScreenLoader.module.css';

export default function FullScreenLoader({ message = 'Loading workspace…' }: { message?: string }) {
  return <main role="status" className={styles.screen}><span className={styles.spinner} aria-hidden="true" /><span>{message}</span></main>;
}
