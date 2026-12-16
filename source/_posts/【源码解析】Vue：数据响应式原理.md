---
title: 【源码解析】Vue：数据响应式原理
date: 2026-11-20 17:55:19
tags:
	- Vue
	- 源码
	- 数据响应式
cover_picture: /images/vue.png
---



# 数据响应式原理

## Vue2
通过Object.defineProperty()拦截对象的`get()`和`set()`方法，将对象的数据变为可观测

### 对象某一属性可观测化

```javascript
let obj = {}

let val = 0
Object.defineProperty(obj, "a", {
    enumberable: true,
    configurable: true,
    get() {
        return val
    },
    set(newV) {
        val = newV
    }
})

console.log(obj.a, val) // undefined, 0

obj.a = 3

console.log(obj.a, val) // 3, 3
```

上述代码中，`obj.a`变为可观测，每当对该数据进行读写时，都会触发`get()`与`set()`操作，当修改其值时，`val`的值页同时变化

### 对象可观测
使用递归将对象中的所有属性转换为可观测对象

```javascript
var data = {
	name:'wsw',
	info:[
		27,
		{ sex:1 }
	]
}
function Observe(data){
	if(Array.isArray(data)){
		data.__proto__ = arrayMethods;
		this.ObserverArray(data)
	}else{
		walk(data);
	}
}
function ObserverArray(value){
	for(let i = 0; i< value.length;i++){
		Observe(value[i])
	}
}
function walk(data){
	let keys = Object.keys(data);
	keys.forEach((key) => {
		defineReactive(data,key,data[key])
	})
}
function defineReactive(data,key,value) {
    Observe(value)
    Object.defineProperty(data,key,{
        get() {
            return value
        },
        set(newV) {
            if(newV == value)return;
            console.log("数据修改")
            Observe(newV) 
            value = newV;
        }
    })
}

// 重写数组的方法 push/shift/unshift/pop/reverse/sort/splice
let oldArrayMethods = Array.prototype;
let arrayMethods = Object.create(oldArrayMethods);
const methods = [
    'push',
    "shift",
    "unshift",
    "pop",
    "reverse",
    "sort",
    "splice"
]
methods.forEach( method => {
    arrayMethods[method] = function (...args) {
        const result = oldArrayMethods[method].apply(this,args);
        let inserted;
        let ob = this.__ob__;
        switch (method) {
            case 'push':
                break;
            case 'shift':
                break;
            case 'unshift':
                inserted = args;
                break;
            case 'pop':
                break;
            case 'reverse':
                break;
            case 'sort':
                break;
            case 'splice':
                inserted = args.splice(2)
                break;
            default:
                break;
        }
        if(inserted)ob.ObserverArray(inserted); // 当新增属性继续观测
        return result;
    }
})
```

### 依赖收集
在`get()`中收集依赖，在`set()`中通知依赖更新


