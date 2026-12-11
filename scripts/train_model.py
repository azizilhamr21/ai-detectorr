"""Train a small CIFAKE classifier; never use the held-out test split."""
import argparse
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import torch
from torch import nn
from torch.utils.data import DataLoader
from tqdm import tqdm
from ml.baseline import ARCH, LABELS, LightweightCNN, ManifestDataset, read_splits


def atomic_save(data, target):
    temp = target.with_suffix(target.suffix + '.tmp')
    torch.save(data, temp)
    temp.replace(target)


def atomic_json(data, target):
    temp = target.with_suffix(target.suffix + '.tmp')
    temp.write_text(json.dumps(data, indent=2), encoding='utf-8')
    temp.replace(target)


def subset(rows, limit, seed):
    if not limit:
        return rows
    result = []
    for label in LABELS:
        group = [row for row in rows if row[1] == label]
        random.Random(seed + label).shuffle(group)
        result.extend(group[:limit])
    return result


def run_epoch(model, loader, device, optimizer, desc, progress=True):
    training = optimizer is not None
    model.train(training)
    criterion = nn.CrossEntropyLoss()
    total, correct, loss_sum = 0, 0, 0.0
    with torch.set_grad_enabled(training), tqdm(loader, desc=desc, unit='batch', disable=not progress, dynamic_ncols=True) as bar:
        for x, y in bar:
            x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
            if training:
                optimizer.zero_grad(set_to_none=True)
            logits = model(x)
            loss = criterion(logits, y)
            if not torch.isfinite(loss).item():
                raise RuntimeError('Non-finite loss; training stopped')
            if training:
                loss.backward()
                optimizer.step()
            n = y.size(0)
            total += n
            loss_sum += loss.item() * n
            correct += (logits.argmax(1) == y).sum().item()
            bar.set_postfix(loss=f'{loss_sum/total:.4f}', acc=f'{correct/total:.2%}', refresh=False)
    if not total:
        raise ValueError('Empty DataLoader')
    return {'loss': loss_sum/total, 'accuracy': correct/total, 'samples': total}


def make_loader(dataset, args, device, epoch, shuffle):
    generator = torch.Generator().manual_seed(args.seed + epoch)
    return DataLoader(dataset, batch_size=args.batch_size, shuffle=shuffle,
                      num_workers=args.workers, pin_memory=device.type == 'cuda', generator=generator)


def train(args):
    if min(args.epochs, args.batch_size, args.patience, args.threads) < 1 or args.workers < 0 or args.limit_per_class < 0 or not 0 < args.lr < 1:
        raise ValueError('Invalid training configuration')
    if args.device == 'cuda' and not torch.cuda.is_available():
        raise RuntimeError('CUDA unavailable; run GPU verification before training')
    device = torch.device(args.device)
    torch.set_num_threads(args.threads)
    rows, fingerprint = read_splits(args.manifests)
    train_ds = ManifestDataset(args.data, subset(rows['train'], args.limit_per_class, args.seed))
    val_ds = ManifestDataset(args.data, subset(rows['validation'], args.limit_per_class, args.seed))
    output = Path(args.output).resolve()
    if output.is_relative_to(Path(args.data).resolve()) or output.is_relative_to(Path(args.manifests).resolve()):
        raise ValueError('Output must be outside dataset folders')
    output.mkdir(parents=True, exist_ok=True)
    last = output / 'last.pt'
    config = {'architecture': ARCH, 'fingerprint': fingerprint, 'batch_size': args.batch_size,
              'lr': args.lr, 'seed': args.seed, 'patience': args.patience,
              'limit_per_class': args.limit_per_class, 'device': device.type,
              'train_samples': len(train_ds), 'validation_samples': len(val_ds)}
    if not args.resume and any(output.iterdir()):
        raise ValueError('Output directory is not empty; use a new directory or --resume')
    model = LightweightCNN().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    history, best_state, best_loss, best_epoch, stale, start = [], None, float('inf'), 0, 0, 1
    if args.resume:
        state = torch.load(last, map_location='cpu', weights_only=True)
        if state['config'] != config:
            raise ValueError('Resume configuration or dataset manifest differs from checkpoint')
        model.load_state_dict(state['model_state'])
        optimizer.load_state_dict(state['optimizer_state'])
        history, best_state, best_loss, best_epoch, stale = (state[k] for k in ('history', 'best_state', 'best_loss', 'best_epoch', 'stale'))
        start = state['epoch'] + 1
        del state
    else:
        # Initialize weights deterministically before the first epoch.
        torch.manual_seed(args.seed)
        model = LightweightCNN().to(device)
        optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    print(f'Device: {device} | train: {len(train_ds):,} | validation: {len(val_ds):,} | batch: {args.batch_size}', flush=True)
    print('SMOKE RUN — not a deployable trained model' if args.limit_per_class else 'FULL BASELINE TRAINING', flush=True)
    print(f'Output: {output}', flush=True)
    for epoch in range(start, args.epochs + 1):
        if stale >= args.patience:
            print('Early stopping: patience already reached.', flush=True)
            break
        torch.manual_seed(args.seed + epoch)
        if device.type == 'cuda':
            torch.cuda.manual_seed_all(args.seed + epoch)
        begun = time.monotonic()
        train_metrics = run_epoch(model, make_loader(train_ds, args, device, epoch, True), device, optimizer, f'Epoch {epoch}/{args.epochs} train', not args.no_progress)
        val_metrics = run_epoch(model, make_loader(val_ds, args, device, epoch, False), device, None, f'Epoch {epoch}/{args.epochs} val', not args.no_progress)
        history.append({'epoch': epoch, 'train': train_metrics, 'validation': val_metrics, 'seconds': round(time.monotonic()-begun, 2)})
        if val_metrics['loss'] < best_loss:
            best_loss, best_epoch, stale = val_metrics['loss'], epoch, 0
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        else:
            stale += 1
        atomic_save({'config': config, 'epoch': epoch, 'model_state': model.state_dict(),
                     'optimizer_state': optimizer.state_dict(), 'history': history, 'best_state': best_state,
                     'best_loss': best_loss, 'best_epoch': best_epoch, 'stale': stale}, last)
        export_best(output, config, history, best_state, best_loss, best_epoch)
        print(f'Epoch {epoch}: train acc={train_metrics["accuracy"]:.2%} | val acc={val_metrics["accuracy"]:.2%} | val loss={val_metrics["loss"]:.4f} | checkpoint saved', flush=True)
        if stale >= args.patience:
            print('Early stopping: validation loss did not improve.', flush=True)
            break
    if not history:
        raise RuntimeError('No completed epochs')
    export_best(output, config, history, best_state, best_loss, best_epoch)
    print(f'Training: PASS | best epoch: {best_epoch} | best validation loss: {best_loss:.4f}', flush=True)
    return history


def export_best(output, config, history, best_state, best_loss, best_epoch):
    atomic_save({'architecture': ARCH, 'model_state': best_state, 'labels': LABELS,
                 'input': {'size': 32, 'color': 'RGB', 'layout': 'CHW', 'range': [0, 1]},
                 'smoke': bool(config['limit_per_class']), 'best_epoch': best_epoch,
                 'manifest_sha256': config['fingerprint']}, output / 'best.pt')
    atomic_json({'config': config, 'best_epoch': best_epoch, 'best_validation_loss': best_loss,
                 'history': history, 'held_out_test_evaluated': False}, output / 'training_report.json')


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data', type=Path, default=ROOT / 'datasets/raw/cifake')
    p.add_argument('--manifests', type=Path, default=ROOT / 'datasets/processed/cifake')
    p.add_argument('--output', type=Path, default=ROOT / 'models/cifake_cnn_v1')
    p.add_argument('--device', choices=['cuda', 'cpu'], default='cuda')
    p.add_argument('--epochs', type=int, default=10)
    p.add_argument('--batch-size', type=int, default=64)
    p.add_argument('--workers', type=int, default=0)
    p.add_argument('--threads', type=int, default=4)
    p.add_argument('--lr', type=float, default=0.001)
    p.add_argument('--patience', type=int, default=3)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--limit-per-class', type=int, default=0)
    p.add_argument('--resume', action='store_true')
    p.add_argument('--no-progress', action='store_true')
    return p


if __name__ == '__main__':
    try:
        train(parser().parse_args())
    except KeyboardInterrupt:
        print('\nInterrupted. Resume from last completed epoch if last.pt exists.', flush=True)
        raise SystemExit(130)
